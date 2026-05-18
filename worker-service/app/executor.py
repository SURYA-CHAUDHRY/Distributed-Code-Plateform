import base64
import concurrent.futures
import io
import logging
import shlex
import socket
import tarfile
from dataclasses import dataclass
from typing import Optional

import docker
from docker.errors import DockerException
from docker.models.containers import Container
from requests.exceptions import ReadTimeout

from app.config import settings
from app.languages import LanguageSpec, SUPPORTED_LANGUAGES, build_specs

logger = logging.getLogger(__name__)

RUNNER_UID = 1000
RUNNER_GID = 1000


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool
    error: Optional[str] = None


def truncate_output(text: str) -> str:
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) <= settings.max_output_bytes:
        return text
    truncated = encoded[: settings.max_output_bytes].decode("utf-8", errors="replace")
    return truncated + "\n...[output truncated]"


def _decode(data: bytes | None) -> str:
    if not data:
        return ""
    return truncate_output(data.decode("utf-8", errors="replace"))


def build_files_tar(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name, content in files.items():
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            info.mode = 0o644
            info.uid = RUNNER_UID
            info.gid = RUNNER_GID
            tar.addfile(info, io.BytesIO(data))
    buf.seek(0)
    return buf.getvalue()


class DockerExecutor:
    def __init__(self) -> None:
        self.client = docker.from_env()
        self.specs = build_specs(
            python_image=settings.python_execution_image,
            node_image=settings.node_execution_image,
            java_image=settings.java_execution_image,
            cpp_image=settings.cpp_execution_image,
        )

    def run(self, language: str, code: str) -> ExecutionResult:
        if language not in SUPPORTED_LANGUAGES:
            return ExecutionResult(
                stdout="",
                stderr=f"Unsupported language: {language}",
                exit_code=-1,
                timed_out=False,
                error=f"Unsupported language: {language}",
            )
        spec = self.specs[language]
        if spec.stdin:
            return self._run_stdin(spec, code)
        return self._run_compiled(spec, code)

    def _container_sandbox_kwargs(self, run_user: str, *, tmpfs_tmp: bool = True) -> dict:
        kwargs: dict = {
            "network_mode": "none",
            "mem_limit": "256m",
            "nano_cpus": int(0.5 * 1e9),
            "pids_limit": 64,
            "user": run_user,
        }
        if tmpfs_tmp:
            kwargs["tmpfs"] = {"/tmp": "size=16m,mode=1777"}
        return kwargs

    def _run_stdin(self, spec: LanguageSpec, code: str) -> ExecutionResult:
        container: Container | None = None
        try:
            container = self.client.containers.create(
                image=spec.image,
                command=spec.command,
                stdin_open=True,
                read_only=True,
                **self._container_sandbox_kwargs(spec.run_user),
            )
            container.start()

            sock = container.attach_socket(params={"stdin": 1, "stream": 1})
            try:
                sock._sock.sendall(code.encode("utf-8"))
                sock._sock.shutdown(socket.SHUT_WR)
            finally:
                sock.close()

            result = container.wait(timeout=settings.execution_timeout_sec)
            exit_code = result.get("StatusCode", 1)
            stdout = _decode(container.logs(stdout=True, stderr=False))
            stderr = _decode(container.logs(stdout=False, stderr=True))

            return ExecutionResult(
                stdout=stdout,
                stderr=stderr,
                exit_code=exit_code,
                timed_out=False,
            )

        except ReadTimeout:
            if container:
                try:
                    container.kill()
                except DockerException:
                    pass
            return ExecutionResult(
                stdout="",
                stderr="Execution timed out",
                exit_code=-1,
                timed_out=True,
            )

        except Exception as e:
            logger.exception("Docker stdin execution failed")
            return ExecutionResult(
                stdout="",
                stderr="",
                exit_code=-1,
                timed_out=False,
                error=str(e),
            )
        finally:
            if container:
                try:
                    container.remove(force=True)
                except DockerException:
                    pass

    def _run_compiled(self, spec: LanguageSpec, code: str) -> ExecutionResult:
        container: Container | None = None
        assert spec.files and spec.run_cmd

        try:
            sleep_sec = settings.execution_timeout_sec + 15
            files = spec.files(code)
            write_steps = []
            for name, content in files.items():
                encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
                write_steps.append(
                    f"echo {shlex.quote(encoded)} | base64 -d > /tmp/{shlex.quote(name)}"
                )
            run_step = " ".join(shlex.quote(arg) for arg in spec.run_cmd)
            run_steps = []
            if spec.compile_cmd:
                compile_step = " ".join(shlex.quote(arg) for arg in spec.compile_cmd)
                run_steps.append(compile_step)
                # Only native binaries (e.g. C++ ./main) need chmod; Java uses .class files
                if spec.run_cmd and spec.run_cmd[0].startswith("./"):
                    run_steps.append("chmod +x main")
                run_steps.append(run_step)
            else:
                run_steps.append(run_step)
            # tmpfs mounts are often noexec — compile/run on normal writable /tmp instead
            script = (
                "set -e; "
                + "; ".join(write_steps)
                + "; cd /tmp; "
                + "; ".join(run_steps)
            )
            compiled_timeout = settings.execution_timeout_sec + 25

            sandbox = self._container_sandbox_kwargs(spec.run_user, tmpfs_tmp=False)
            container = self.client.containers.create(
                image=spec.image,
                command=["sleep", str(sleep_sec)],
                **sandbox,
            )
            container.start()

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(
                    container.exec_run,
                    ["sh", "-c", script],
                    demux=True,
                    user=spec.run_user,
                )
                try:
                    run_res = future.result(timeout=compiled_timeout)
                except concurrent.futures.TimeoutError:
                    if container:
                        try:
                            container.kill()
                        except DockerException:
                            pass
                    return ExecutionResult(
                        stdout="",
                        stderr="Execution timed out",
                        exit_code=-1,
                        timed_out=True,
                    )

            run_out, run_err = run_res.output if run_res.output else (b"", b"")
            return ExecutionResult(
                stdout=_decode(run_out),
                stderr=_decode(run_err),
                exit_code=run_res.exit_code,
                timed_out=False,
            )

        except Exception as e:
            logger.exception("Docker compiled execution failed")
            return ExecutionResult(
                stdout="",
                stderr="",
                exit_code=-1,
                timed_out=False,
                error=str(e),
            )
        finally:
            if container:
                try:
                    container.kill()
                except DockerException:
                    pass
                try:
                    container.remove(force=True)
                except DockerException:
                    pass
