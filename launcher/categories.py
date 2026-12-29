"""Automatic and manual categorization for discovered AI shortcuts."""

from __future__ import annotations

CATEGORIES: tuple[str, ...] = (
    "AI Assistants",
    "AI Coding Agents",
    "AI Research",
    "Development Tools",
    "Other",
)

# Lowercase keyword rules evaluated in priority order.
CATEGORY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "AI Coding Agents",
        (
            "cursor",
            "windsurf",
            "copilot",
            "cline",
            "aider",
            "codex",
            "claude code",
            "antigravity",
            "devin",
            "replit",
            "trae",
            "roo",
            "opencode",
            "zed",
            "codeium",
            "tabnine",
            "continue",
            "bolt",
            "lovable",
            "v0",
            "sweep",
            "agent",
        ),
    ),
    (
        "AI Research",
        (
            "perplexity",
            "notebooklm",
            "elicit",
            "consensus",
            "semantic scholar",
            "scite",
            "arxiv",
            "hugging face",
            "huggingface",
            "scholar",
            "research",
            "deep research",
            "papers",
            "kaggle",
            "weights",
            "wandb",
        ),
    ),
    (
        "AI Assistants",
        (
            "chatgpt",
            "openai",
            "claude",
            "gemini",
            "bard",
            "copilot",
            "grok",
            "deepseek",
            "mistral",
            "le chat",
            "poe",
            "meta ai",
            "llama",
            "qwen",
            "kimi",
            "pi",
            "character",
            "assistant",
            "chat",
            "ollama",
            "lm studio",
            "lmstudio",
            "jan",
            "open webui",
            "anythingllm",
        ),
    ),
    (
        "Development Tools",
        (
            "vscode",
            "vs code",
            "visual studio",
            "terminal",
            "powershell",
            "cmd",
            "git",
            "github",
            "gitlab",
            "docker",
            "postman",
            "insomnia",
            "pycharm",
            "intellij",
            "webstorm",
            "rider",
            "sublime",
            "notepad++",
            "dbeaver",
            "python",
            "node",
            "wsl",
            "figma",
            "notion",
            "obsidian",
            "slack",
            "discord",
        ),
    ),
)


def categorize_shortcut(
    name: str,
    target_path: str = "",
    arguments: str = "",
    manual_override: str | None = None,
) -> str:
    """Return the manual category if valid, otherwise infer from name/target/args."""
    if manual_override in CATEGORIES:
        return manual_override

    haystack = " ".join((name, target_path, arguments)).lower()
    for category, keywords in CATEGORY_KEYWORDS:
        for kw in keywords:
            if kw in haystack:
                return category
    return "Other"
