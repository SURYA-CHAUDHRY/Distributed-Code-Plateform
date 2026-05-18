from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class LanguageSpec:
    image: str
    run_user: str = "runner"
    stdin: bool = False
    command: Optional[list[str]] = None
    files: Optional[Callable[[str], dict[str, str]]] = None
    compile_cmd: Optional[list[str]] = None
    run_cmd: Optional[list[str]] = None


SUPPORTED_LANGUAGES = frozenset({"python", "javascript", "java", "cpp"})


def build_specs(
    python_image: str,
    node_image: str,
    java_image: str,
    cpp_image: str,
) -> dict[str, LanguageSpec]:
    return {
        "python": LanguageSpec(
            image=python_image,
            stdin=True,
            command=["python", "-u", "-"],
        ),
        "javascript": LanguageSpec(
            image=node_image,
            run_user="node",
            stdin=True,
            command=["node", "-"],
        ),
        "java": LanguageSpec(
            image=java_image,
            run_user="root",
            files=lambda code: {"Main.java": code},
            compile_cmd=["javac", "Main.java"],
            run_cmd=["java", "Main"],
        ),
        "cpp": LanguageSpec(
            image=cpp_image,
            run_user="root",
            files=lambda code: {"main.cpp": code},
            compile_cmd=["g++", "-o", "main", "main.cpp", "-std=c++17"],
            run_cmd=["./main"],
        ),
    }
