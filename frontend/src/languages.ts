export type LanguageId = "python" | "javascript" | "java" | "cpp";

export interface LanguageConfig {
  id: LanguageId;
  label: string;
  monacoLanguage: string;
  defaultCode: string;
}

// Alphabetical by label.
export const LANGUAGES: LanguageConfig[] = [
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
    id: "javascript",
    label: "JavaScript",
    monacoLanguage: "javascript",
    defaultCode: 'console.log("Hello, World!");',
  },
  {
    id: "python",
    label: "Python",
    monacoLanguage: "python",
    defaultCode: 'print("Hello, World!")',
  },
];

export const DEFAULT_LANGUAGE: LanguageId = "cpp";

export function getLanguage(id: LanguageId): LanguageConfig {
  return LANGUAGES.find((l) => l.id === id) ?? LANGUAGES[0];
}
