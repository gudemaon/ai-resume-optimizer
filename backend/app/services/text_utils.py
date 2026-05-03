import re
from typing import Iterable, List


COMMON_SKILLS = [
    "Python",
    "Java",
    "C++",
    "C#",
    "Go",
    "JavaScript",
    "TypeScript",
    "HTML",
    "CSS",
    "Vue",
    "React",
    "Next.js",
    "Tailwind CSS",
    "Node.js",
    "Express",
    "FastAPI",
    "Flask",
    "Django",
    "Spring",
    "Spring Boot",
    "MyBatis",
    "MySQL",
    "PostgreSQL",
    "SQLite",
    "Redis",
    "MongoDB",
    "Elasticsearch",
    "SQL",
    "Docker",
    "Kubernetes",
    "Linux",
    "Nginx",
    "Git",
    "GitHub",
    "RESTful API",
    "HTTP",
    "WebSocket",
    "JWT",
    "OAuth",
    "Selenium",
    "Playwright",
    "Scrapy",
    "LangChain",
    "LlamaIndex",
    "ChromaDB",
    "FAISS",
    "RAG",
    "OpenAI API",
    "大语言模型",
    "LLM",
    "Agent",
    "Prompt Engineering",
    "向量数据库",
    "MCP",
    "DeepSeek",
    "通义千问",
    "Kimi",
    "PyTorch",
    "TensorFlow",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "机器学习",
    "深度学习",
    "数据结构",
    "算法",
    "微服务",
    "单元测试",
    "接口测试",
    "自动化测试",
]

SECTION_ALIASES = {
    "education": ["教育经历", "教育背景", "学习经历", "教育"],
    "skills": ["专业技能", "技能清单", "技能", "技术栈", "技术能力"],
    "projects": ["项目经历", "项目经验", "项目实践", "个人项目", "课程项目"],
    "internships": ["实习经历", "工作经历", "实践经历", "校园经历"],
    "evaluation": ["自我评价", "个人评价", "个人总结", "自我介绍"],
}


def normalize_lines(text: str) -> List[str]:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    return [line.strip(" \t-•·|、") for line in cleaned.splitlines() if line.strip(" \t-•·|、")]


def normalize_skill(skill: str) -> str:
    aliases = {
        "js": "JavaScript",
        "ts": "TypeScript",
        "vue.js": "Vue",
        "react.js": "React",
        "node": "Node.js",
        "nodejs": "Node.js",
        "next": "Next.js",
        "nextjs": "Next.js",
        "tailwind": "Tailwind CSS",
        "tailwindcss": "Tailwind CSS",
        "postgres": "PostgreSQL",
        "postgresql": "PostgreSQL",
        "mysql": "MySQL",
        "sqlite": "SQLite",
        "fast api": "FastAPI",
        "restful": "RESTful API",
        "restful api": "RESTful API",
        "openai": "OpenAI API",
        "llm": "LLM",
        "大模型": "大语言模型",
        "大语言模型": "大语言模型",
        "prompt": "Prompt Engineering",
        "prompt engineering": "Prompt Engineering",
        "提示词工程": "Prompt Engineering",
        "向量库": "向量数据库",
        "sklearn": "Scikit-learn",
    }
    key = skill.strip().lower()
    return aliases.get(key, skill.strip())


def find_skills(text: str, candidates: Iterable[str] = COMMON_SKILLS) -> List[str]:
    found: List[str] = []
    lowered = text.lower()
    for skill in candidates:
        escaped = re.escape(skill.lower())
        if re.search(rf"(?<![a-z0-9+#.]){escaped}(?![a-z0-9+#.])", lowered):
            found.append(normalize_skill(skill))

    slash_or_comma_parts = re.split(r"[,，、/|；;\s]+", text)
    for part in slash_or_comma_parts:
        normalized = normalize_skill(part)
        if normalized in COMMON_SKILLS:
            found.append(normalized)
    return list(dict.fromkeys(found))


def split_sections(text: str) -> dict[str, str]:
    lines = normalize_lines(text)
    heading_to_key = {}
    for key, names in SECTION_ALIASES.items():
        for name in names:
            heading_to_key[name] = key

    sections: dict[str, list[str]] = {key: [] for key in SECTION_ALIASES}
    current_key = "profile"
    sections[current_key] = []

    for line in lines:
        pure = re.sub(r"[:：\s]+$", "", line)
        matched_key = heading_to_key.get(pure)
        if not matched_key:
            for heading, key in heading_to_key.items():
                if pure.startswith(heading) and len(pure) <= len(heading) + 8:
                    matched_key = key
                    break
        if matched_key:
            current_key = matched_key
            continue
        sections.setdefault(current_key, []).append(line)

    return {key: "\n".join(value).strip() for key, value in sections.items()}


def split_section(text: str, names: Iterable[str], stop_names: Iterable[str]) -> str:
    name_pattern = "|".join(re.escape(n) for n in names)
    stop_pattern = "|".join(re.escape(n) for n in stop_names)
    match = re.search(rf"({name_pattern})[:：]?\s*(.*?)(?=\n\s*({stop_pattern})[:：]?\s*|\Z)", text, re.S)
    return match.group(2).strip() if match else ""


def clamp_score(value: float) -> int:
    return max(0, min(100, round(value)))


def contains_any(text: str, words: Iterable[str]) -> bool:
    return any(word and word in text for word in words)
