import re
from typing import Any, Dict, List

from app.schemas import Education, Experience, ResumeProfile
from app.services.ai_client import AIClient
from app.services.json_tools import extract_json_object
from app.services.text_utils import find_skills, normalize_lines, split_sections


class ResumeStructurer:
    def __init__(self, ai_client: AIClient) -> None:
        self.ai_client = ai_client

    def structure(self, text: str) -> ResumeProfile:
        rule_profile = self._structure_with_rules(text)
        ai_result = self._structure_with_ai(text)
        if not ai_result:
            return rule_profile

        try:
            ai_profile = ResumeProfile.model_validate({**ai_result, "raw_text": text})
        except Exception:
            return rule_profile

        # AI can help with names and descriptions, but skills/projects are enriched by deterministic rules.
        ai_profile.skills = list(dict.fromkeys(rule_profile.skills + ai_profile.skills))
        if rule_profile.projects:
            ai_profile.projects = rule_profile.projects
        if rule_profile.internships:
            ai_profile.internships = rule_profile.internships
        if rule_profile.education:
            ai_profile.education = rule_profile.education
        ai_profile.name = ai_profile.name or rule_profile.name
        ai_profile.phone = ai_profile.phone or rule_profile.phone
        ai_profile.email = ai_profile.email or rule_profile.email
        ai_profile.self_evaluation = ai_profile.self_evaluation or rule_profile.self_evaluation
        return ai_profile

    def _structure_with_ai(self, text: str) -> Dict[str, Any] | None:
        schema = {
            "name": "",
            "phone": "",
            "email": "",
            "education": [{"school": "", "major": "", "degree": "", "start_date": "", "end_date": "", "highlights": []}],
            "projects": [{"name": "", "role": "", "organization": "", "start_date": "", "end_date": "", "tech_stack": [], "description": []}],
            "internships": [{"name": "", "role": "", "organization": "", "start_date": "", "end_date": "", "tech_stack": [], "description": []}],
            "skills": [],
            "self_evaluation": "",
        }
        content = self.ai_client.chat_json(
            "你是专业校招简历解析器，只做事实抽取，不做评分，不编造信息。",
            f"请解析下面的大学生简历，输出稳定 JSON：\n{text[:12000]}",
            schema,
        )
        if not content:
            return None
        try:
            return extract_json_object(content)
        except Exception:
            return None

    def _structure_with_rules(self, text: str) -> ResumeProfile:
        lines = normalize_lines(text)
        sections = split_sections(text)
        profile_text = sections.get("profile", "")
        email = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
        phone = re.search(r"(?:\+?86[- ]?)?1[3-9]\d{9}", text)
        name = self._guess_name(lines)
        skills_text = "\n".join([sections.get("skills", ""), sections.get("projects", ""), sections.get("internships", ""), text])
        skills = find_skills(skills_text)

        return ResumeProfile(
            name=name,
            phone=phone.group(0) if phone else "",
            email=email.group(0) if email else "",
            education=self._parse_education(sections.get("education", "")),
            projects=self._parse_experiences(sections.get("projects", ""), skills, is_internship=False),
            internships=self._parse_experiences(sections.get("internships", ""), skills, is_internship=True),
            skills=skills,
            self_evaluation=sections.get("evaluation", "") or self._guess_evaluation(profile_text),
            raw_text=text,
        )

    def _guess_name(self, lines: List[str]) -> str:
        for line in lines[:8]:
            compact = re.sub(r"\s+", "", line)
            if 2 <= len(compact) <= 8 and not re.search(r"@|1[3-9]\d{9}|简历|求职|本科|硕士|大学|学院", compact):
                return compact
        return ""

    def _parse_education(self, text: str) -> List[Education]:
        if not text:
            return []
        lines = normalize_lines(text)
        blocks = self._split_blocks(lines, ["大学", "学院", "University", "College"])
        education: List[Education] = []
        for block in blocks[:3]:
            joined = " ".join(block)
            school_match = re.search(r"([\u4e00-\u9fa5A-Za-z ]{2,40}(?:大学|学院|University|College))", joined, re.I)
            degree = self._find_first(joined, ["博士", "硕士", "研究生", "本科", "学士", "大专"])
            major_match = re.search(r"(?:专业[:：]?\s*)?([\u4e00-\u9fa5A-Za-z ]{2,30}(?:工程|科学|技术|管理|设计|数学|统计|软件|计算机|人工智能|数据))", joined)
            date_match = re.search(r"(\d{4}[./-]?\d{0,2})\s*[-至~—]\s*(\d{4}[./-]?\d{0,2}|至今|现在)", joined)
            education.append(
                Education(
                    school=school_match.group(1).strip() if school_match else "",
                    major=major_match.group(1).strip() if major_match else "",
                    degree=degree,
                    start_date=date_match.group(1) if date_match else "",
                    end_date=date_match.group(2) if date_match else "",
                    highlights=block[:6],
                )
            )
        return education

    def _parse_experiences(self, text: str, resume_skills: List[str], is_internship: bool) -> List[Experience]:
        if not text:
            return []
        lines = normalize_lines(text)
        title_words = ["项目", "系统", "平台", "网站", "小程序", "实习", "公司", "开发", "工具", "应用"]
        blocks = self._split_blocks(lines, title_words)
        experiences: List[Experience] = []
        for block in blocks[:6]:
            if not block:
                continue
            header = block[0]
            date_match = re.search(r"(\d{4}[./-]?\d{0,2})\s*[-至~—]\s*(\d{4}[./-]?\d{0,2}|至今|现在)", " ".join(block[:2]))
            tech_stack = find_skills("\n".join(block), resume_skills)
            role = self._find_first(" ".join(block[:3]), ["后端开发", "前端开发", "全栈开发", "算法", "数据分析", "测试", "负责人"])
            organization = ""
            if is_internship:
                organization = re.sub(r"[-—|].*", "", header).strip()
            experiences.append(
                Experience(
                    name=header[:80],
                    role=role,
                    organization=organization,
                    start_date=date_match.group(1) if date_match else "",
                    end_date=date_match.group(2) if date_match else "",
                    tech_stack=tech_stack,
                    description=block[1:9] if len(block) > 1 else block[:4],
                )
            )
        return experiences

    def _split_blocks(self, lines: List[str], title_words: List[str]) -> List[List[str]]:
        blocks: List[List[str]] = []
        current: List[str] = []
        for line in lines:
            looks_like_title = len(line) <= 60 and any(word.lower() in line.lower() for word in title_words)
            if current and looks_like_title:
                blocks.append(current)
                current = [line]
            else:
                current.append(line)
        if current:
            blocks.append(current)
        return blocks

    def _find_first(self, text: str, candidates: List[str]) -> str:
        for candidate in candidates:
            if candidate in text:
                return candidate
        return ""

    def _guess_evaluation(self, text: str) -> str:
        lines = [line for line in normalize_lines(text) if len(line) > 20]
        return lines[-1] if lines else ""
