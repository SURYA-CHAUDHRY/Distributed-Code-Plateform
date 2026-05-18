export type LanguageId = "python" | "javascript" | "java" | "cpp";

export interface LanguageConfig {
  id: LanguageId;
  label: string;
  monacoLanguage: string;
  defaultCode: string;
}

export const LANGUAGES: LanguageConfig[] = [
  {
    id: "python",
    label: "Python",
    monacoLanguage: "python",
    defaultCode: 'print("Hello, World!")',
  },
  {
    id: "javascript",
    label: "JavaScript",
    monacoLanguage: "javascript",
    defaultCode: 'console.log("Hello, World!");',
  },
  {
    id: "java",
    label: "Java",
    monacoLanguage: "java",
    defaultCode: `public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}`,
  },
  {
    id: "cpp",
    label: "C++",
    monacoLanguage: "cpp",
    defaultCode: `#include <iostream>
using namespace std;

int main() {
    cout << "Hello, World!" << endl;
    return 0;
}`,
  },
];

export const DEFAULT_LANGUAGE: LanguageId = "python";

export function getLanguage(id: LanguageId): LanguageConfig {
  return LANGUAGES.find((l) => l.id === id) ?? LANGUAGES[0];
}
