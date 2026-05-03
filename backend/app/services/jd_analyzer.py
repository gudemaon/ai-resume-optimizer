import re
from typing import Any, Dict, List

from app.schemas import JDAnalysis
from app.services.ai_client import AIClient
from app.services.json_tools import extract_json_object
from app.services.text_utils import find_skills, normalize_lines


class JDAnalyzer:
    def __init__(self, ai_client: AIClient) -> None:
        self.ai_client = ai_client

    def analyze(self, text: str) -> JDAnalysis:
        rule_result = self._analyze_with_rules(text)
        ai_result = self._analyze_with_ai(text)
        if not ai_result:
            return rule_result
        try:
            ai_jd = JDAnalysis.model_validate({**ai_result, "raw_text": text})
        except Exception:
            return rule_result

        # Keyword extraction and weights are deterministic. AI may only help fill title or requirement wording.
        ai_jd.required_skills = rule_result.required_skills
        ai_jd.bonus_skills = rule_result.bonus_skills
        ai_jd.keyword_weights = rule_result.keyword_weights
        ai_jd.education_requirement = rule_result.education_requirement or ai_jd.education_requirement
        ai_jd.project_requirements = rule_result.project_requirements or ai_jd.project_requirements
        ai_jd.job_title = rule_result.job_title or ai_jd.job_title
        return ai_jd

    def _analyze_with_ai(self, text: str) -> Dict[str, Any] | None:
        schema = {
            "job_title": "",
            "required_skills": [],
            "bonus_skills": [],
            "education_requirement": "",
            "project_requirements": [],
            "keyword_weights": {},
        }
        content = self.ai_client.chat_json(
            "你是校招 JD 信息抽取器，只提取事实，不做匹配评分。",
            f"请分析下面招聘岗位描述：\n{text[:10000]}",
            schema,
        )
        if not content:
            return None
        try:
            return extract_json_object(content)
        except Exception:
            return None

    def _analyze_with_rules(self, text: str) -> JDAnalysis:
        required_text, bonus_text = self._split_required_bonus(text)
        required = find_skills(required_text)
        bonus = find_skills(bonus_text)

        for skill in find_skills(text):
            if skill not in required and skill not in bonus:
                context = self._skill_context(text, skill)
                if any(word in context for word in ["加分", "优先", "bonus", "plus", "更佳", "熟悉者优先"]):
                    bonus.append(skill)
                else:
                    required.append(skill)

        required = list(dict.fromkeys(required))
        bonus = [skill for skill in dict.fromkeys(bonus) if skill not in required]

        return JDAnalysis(
            job_title=self._guess_title(text),
            required_skills=required,
            bonus_skills=bonus,
            education_requirement=self._guess_education(text),
            project_requirements=self._guess_project_requirements(text),
            keyword_weights=self._fixed_weights(required, bonus),
            raw_text=text,
        )

    def _skill_context(self, text: str, skill: str) -> str:
        idx = text.lower().find(skill.lower())
        if idx < 0:
            return ""
        return text[max(0, idx - 40) : idx + len(skill) + 40].lower()

    def _split_required_bonus(self, text: str) -> tuple[str, str]:
        bonus_match = re.search(r"(加分项|优先条件|优先考虑|bonus|plus)[:：]?", text, re.I)
        if not bonus_match:
            return text, ""
        return text[: bonus_match.start()], text[bonus_match.end() :]

    def _guess_title(self, text: str) -> str:
        lines = normalize_lines(text)
        for line in lines[:8]:
            if any(word in line for word in ["工程师", "开发", "实习生", "算法", "前端", "后端", "数据", "产品", "测试"]):
                return re.sub(r"^(岗位名称|职位名称|招聘岗位)[:：]\s*", "", line)[:50]
        return "目标岗位"

    def _guess_education(self, text: str) -> str:
        match = re.search(r"(博士|硕士|研究生|本科|大专|学士)(?:及以上|以上|或以上)?", text)
        return match.group(0) if match else "未明确"

    def _guess_project_requirements(self, text: str) -> list[str]:
        lines = normalize_lines(text)
        picked = [
            line
            for line in lines
            if any(word in line for word in ["项目", "经验", "系统", "平台", "上线", "部署", "接口", "数据库"])
        ]
        return picked[:6]

    def _fixed_weights(self, required: list[str], bonus: list[str]) -> dict[str, float]:
        weights: dict[str, float] = {}
        for index, skill in enumerate(required):
            weights[skill] = max(0.08, 0.18 - index * 0.015)
        for index, skill in enumerate(bonus):
            weights[skill] = max(0.04, 0.08 - index * 0.01)
        total = sum(weights.values())
        if total <= 0:
            return {}
        return {skill: round(value / total, 3) for skill, value in weights.items()}
