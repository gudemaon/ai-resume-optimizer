from app.schemas import (
    CompleteReport,
    JDAnalysis,
    MatchReport,
    ResumeProfile,
    ScoreBreakdown,
    SentenceRewrite,
    Suggestion,
)
from app.services.ai_client import AIClient
from app.services.text_utils import clamp_score


class ResumeScorer:
    """Deterministic scoring. AI is not used for scores."""

    def __init__(self, ai_client: AIClient) -> None:
        self.ai_client = ai_client

    def analyze(self, resume: ResumeProfile, jd: JDAnalysis) -> MatchReport:
        jd_keywords = list(dict.fromkeys(jd.required_skills + jd.bonus_skills + list(jd.keyword_weights.keys())))
        resume_text = self._resume_text(resume)
        matched = [kw for kw in jd_keywords if self._contains_keyword(resume_text, kw)]
        missing = [kw for kw in jd_keywords if kw not in matched]

        skill_score = self._skill_score(jd, matched)
        project_score = self._project_score(resume, jd, matched)
        internship_score = self._internship_score(resume, matched)
        education_score = self._education_score(resume, jd)
        expression_score = self._expression_score(resume)

        total = (
            skill_score * 0.40
            + project_score * 0.30
            + internship_score * 0.15
            + education_score * 0.10
            + expression_score * 0.05
        )
        score = ScoreBreakdown(
            total_score=clamp_score(total),
            skill_score=skill_score,
            project_score=project_score,
            internship_score=internship_score,
            education_score=education_score,
            expression_score=expression_score,
        )
        delivery_level = self._delivery_level(score.total_score, missing, jd.required_skills)
        suggestions = self._build_suggestions(resume, jd, matched, missing)
        optimized_examples = self._optimized_project_examples(resume, jd, missing)
        sentence_rewrites = self._sentence_rewrites(resume, jd, missing)
        complete_report = self._complete_report(
            resume=resume,
            jd=jd,
            score=score,
            matched=matched,
            missing=missing,
            delivery_level=delivery_level,
            optimized_examples=optimized_examples,
        )

        return MatchReport(
            resume=resume,
            jd=jd,
            score=score,
            matched_keywords=matched,
            missing_keywords=missing,
            delivery_level=delivery_level,
            summary=self._summary(score, jd.job_title, missing, delivery_level),
            suggestions=suggestions,
            optimized_project_examples=optimized_examples,
            sentence_rewrites=sentence_rewrites,
            complete_report=complete_report,
        )

    def _resume_text(self, resume: ResumeProfile) -> str:
        parts = [resume.raw_text, " ".join(resume.skills), resume.self_evaluation]
        for item in resume.education:
            parts.extend([item.school, item.major, item.degree, " ".join(item.highlights)])
        for exp in resume.projects + resume.internships:
            parts.extend([exp.name, exp.role, exp.organization, " ".join(exp.tech_stack), " ".join(exp.description)])
        return " ".join(parts).lower()

    def _contains_keyword(self, resume_text: str, keyword: str) -> bool:
        return keyword.lower() in resume_text

    def _skill_score(self, jd: JDAnalysis, matched: list[str]) -> int:
        if not jd.required_skills and not jd.bonus_skills:
            return 70
        required_hits = sum(1 for skill in jd.required_skills if skill in matched)
        bonus_hits = sum(1 for skill in jd.bonus_skills if skill in matched)
        required_score = required_hits / max(1, len(jd.required_skills)) * 80
        bonus_score = bonus_hits / max(1, len(jd.bonus_skills)) * 20 if jd.bonus_skills else 0
        return clamp_score(required_score + bonus_score)

    def _project_score(self, resume: ResumeProfile, jd: JDAnalysis, matched: list[str]) -> int:
        if not resume.projects:
            return 25
        project_text = " ".join(
            " ".join([p.name, p.role, " ".join(p.tech_stack), " ".join(p.description)]) for p in resume.projects
        )
        action_words = ["负责", "设计", "实现", "开发", "优化", "部署", "测试", "联调", "封装", "重构"]
        engineering_words = ["接口", "数据库", "缓存", "权限", "日志", "异常", "性能", "Docker", "Linux", "Git", "API"]
        action_score = min(25, sum(1 for word in action_words if word in project_text) * 4)
        engineering_score = min(25, sum(1 for word in engineering_words if word in project_text) * 4)
        keyword_score = min(30, sum(1 for skill in matched if skill.lower() in project_text.lower()) * 6)
        quantity_score = min(20, len(resume.projects) * 10)
        return clamp_score(action_score + engineering_score + keyword_score + quantity_score)

    def _internship_score(self, resume: ResumeProfile, matched: list[str]) -> int:
        if not resume.internships:
            return 40
        internship_text = " ".join(" ".join([i.name, i.role, i.organization, " ".join(i.description)]) for i in resume.internships)
        keyword_hits = sum(1 for skill in matched if skill.lower() in internship_text.lower())
        detail_bonus = min(25, sum(word in internship_text for word in ["负责", "参与", "上线", "测试", "接口", "数据"]) * 5)
        return clamp_score(60 + min(15, keyword_hits * 5) + detail_bonus)

    def _education_score(self, resume: ResumeProfile, jd: JDAnalysis) -> int:
        if not jd.education_requirement or jd.education_requirement == "未明确":
            return 80
        edu_text = " ".join([e.degree + e.school + e.major for e in resume.education])
        if not edu_text:
            return 45
        level = self._education_level(edu_text)
        required_level = self._education_level(jd.education_requirement) or 3
        return 90 if level >= required_level else 60

    def _education_level(self, text: str) -> int:
        if "博士" in text:
            return 5
        if "硕士" in text or "研究生" in text:
            return 4
        if "本科" in text or "学士" in text:
            return 3
        if "大专" in text:
            return 2
        return 1

    def _expression_score(self, resume: ResumeProfile) -> int:
        text = resume.raw_text
        measurable = len([ch for ch in text if ch.isdigit()])
        verbs = sum(word in text for word in ["负责", "实现", "设计", "优化", "提升", "降低", "完成", "部署", "测试", "联调"])
        vague = sum(word in text for word in ["了解", "熟悉", "参与", "学习能力强", "认真负责"])
        score = 55 + min(25, measurable * 2) + min(25, verbs * 5) - min(20, vague * 4)
        return clamp_score(score)

    def _delivery_level(self, total: int, missing: list[str], required: list[str]) -> str:
        required_missing = [skill for skill in missing if skill in required]
        if total >= 85 and not required_missing:
            return "强烈推荐投递"
        if total >= 70 and len(required_missing) <= 1:
            return "推荐投递"
        if total >= 55:
            return "谨慎投递"
        return "暂不推荐投递"

    def _build_suggestions(
        self,
        resume: ResumeProfile,
        jd: JDAnalysis,
        matched: list[str],
        missing: list[str],
    ) -> list[Suggestion]:
        suggestions: list[Suggestion] = []
        if missing:
            suggestions.append(
                Suggestion(
                    category="关键词补齐",
                    problem=f"简历缺少 JD 中的关键词：{', '.join(missing[:8])}",
                    suggestion="只补充你真实做过的技术，并把关键词放到技能栏和项目描述里各出现一次。",
                    example=f"技能栏可补充：{', '.join(missing[:6])}",
                )
            )
        if resume.projects:
            suggestions.append(
                Suggestion(
                    category="项目经历",
                    problem="项目经历需要更清楚地体现个人职责、技术方案和结果。",
                    suggestion="把每个项目改成“背景 + 个人负责 + 技术实现 + 结果”的写法。",
                    example="负责登录与权限模块，基于 FastAPI 设计 RESTful API，使用 SQLite 建立用户表和权限表，并完成接口测试与 Docker 部署。",
                )
            )
        else:
            suggestions.append(
                Suggestion(
                    category="项目经历",
                    problem="未识别到项目经历，开发岗评分会明显偏低。",
                    suggestion="至少补充 1-2 个课程项目或个人项目，写清技术栈、个人职责、功能模块和结果。",
                )
            )
        if not resume.internships:
            suggestions.append(
                Suggestion(
                    category="实习经历",
                    problem="未识别到实习经历。",
                    suggestion="没有实习时，可以强化课程项目、比赛项目、GitHub 链接或部署地址，证明工程实践能力。",
                )
            )
        suggestions.append(
            Suggestion(
                category="开发者表达",
                problem="“熟悉、了解、参与”这类表达偏空泛。",
                suggestion="改成可验证表达：做了什么模块、用了什么技术、解决了什么问题、结果如何。",
                example="将“熟悉数据库”改为“基于 SQLite 设计用户、岗位、评分报告 3 张核心表，并封装 CRUD 接口”。",
            )
        )
        return suggestions

    def _sentence_rewrites(self, resume: ResumeProfile, jd: JDAnalysis, missing: list[str]) -> list[SentenceRewrite]:
        rewrites: list[SentenceRewrite] = []
        target_skills = ", ".join((jd.required_skills + jd.bonus_skills + missing)[:5])
        for project in resume.projects[:3]:
            original = self._pick_original_sentence(project.description) or project.name
            if not original:
                continue
            improved = (
                f"负责{project.name or '项目'}核心模块开发，围绕{jd.job_title or '目标岗位'}要求，"
                f"使用{target_skills or '相关技术栈'}完成接口设计、数据建模、测试联调和部署，并补充可量化结果。"
            )
            rewrites.append(
                SentenceRewrite(
                    original=original,
                    improved=improved,
                    reason="原句偏概括，修改后补充了个人职责、技术栈、工程动作和结果导向。",
                )
            )
        if not rewrites:
            rewrites.append(
                SentenceRewrite(
                    original="参与项目开发。",
                    improved=(
                        f"负责核心功能模块设计与实现，使用{target_skills or '岗位相关技术'}完成接口、数据库、测试和部署，"
                        "并用功能数量、性能指标或上线结果证明产出。"
                    ),
                    reason="避免只写“参与”，要写清自己具体完成了什么。",
                )
            )
        return rewrites

    def _pick_original_sentence(self, descriptions: list[str]) -> str:
        if not descriptions:
            return ""
        vague_words = ["参与", "负责", "熟悉", "了解", "完成"]
        for line in descriptions:
            if any(word in line for word in vague_words):
                return line
        return descriptions[0]

    def _optimized_project_examples(self, resume: ResumeProfile, jd: JDAnalysis, missing: list[str]) -> list[str]:
        target_skills = ", ".join((jd.required_skills + jd.bonus_skills + missing)[:6])
        title = jd.job_title or "目标开发岗位"
        examples: list[str] = []
        for project in resume.projects[:2]:
            project_name = project.name or "个人项目"
            examples.append(
                f"{project_name}：面向{title}，建议突出 {target_skills or '岗位关键词'}。"
                "可改写为：负责核心功能模块设计与实现，完成接口设计、数据建模、异常处理、测试和部署，"
                "并用功能数量、响应时间、用户量或自动化程度量化结果。"
            )
        if not examples:
            examples.append(
                f"建议新增项目：AI 简历优化系统。使用 Python + FastAPI 实现简历解析、JD 分析和固定公式评分，"
                f"结合 {target_skills or '岗位关键词'} 生成可执行的优化建议，并提供 Docker 部署。"
            )
        return examples

    def _complete_report(
        self,
        resume: ResumeProfile,
        jd: JDAnalysis,
        score: ScoreBreakdown,
        matched: list[str],
        missing: list[str],
        delivery_level: str,
        optimized_examples: list[str],
    ) -> CompleteReport:
        strengths = self._strengths(resume, score, matched)
        weaknesses = self._weaknesses(resume, score, missing)
        return CompleteReport(
            overall_review=[
                f"岗位：{jd.job_title or '目标岗位'}；总分：{score.total_score}；推荐投递等级：{delivery_level}。",
                self._summary(score, jd.job_title, missing, delivery_level),
            ][0],
            resume_strengths=strengths,
            major_weaknesses=weaknesses,
            matched_keywords=matched,
            missing_keywords=missing,
            project_rewrite_suggestions=optimized_examples,
            skill_improvement_plan=self._skill_plan(jd, missing),
            delivery_advice=self._delivery_advice(delivery_level, score, missing),
        )

    def _strengths(self, resume: ResumeProfile, score: ScoreBreakdown, matched: list[str]) -> list[str]:
        strengths: list[str] = []
        if matched:
            strengths.append(f"已命中 {len(matched)} 个岗位关键词：{', '.join(matched[:8])}。")
        if resume.projects:
            strengths.append(f"简历中包含 {len(resume.projects)} 段项目经历，可用于支撑开发能力。")
        if score.education_score >= 80:
            strengths.append("教育背景基本满足岗位学历要求。")
        if score.expression_score >= 75:
            strengths.append("简历中已有一定数量的动作词和可量化信息。")
        return strengths or ["当前简历具备基础信息，但还需要补充更多岗位相关证据。"]

    def _weaknesses(self, resume: ResumeProfile, score: ScoreBreakdown, missing: list[str]) -> list[str]:
        weaknesses: list[str] = []
        if missing:
            weaknesses.append(f"缺少关键技能词：{', '.join(missing[:8])}。")
        if score.project_score < 70:
            weaknesses.append("项目经历与岗位要求的关联度还不够强，需要补充技术方案、职责和结果。")
        if not resume.internships:
            weaknesses.append("未识别到实习经历，需要用高质量项目或部署链接弥补实践证明。")
        if score.expression_score < 70:
            weaknesses.append("表达偏概括，建议减少“熟悉/了解/参与”，改成可验证产出。")
        return weaknesses or ["主要短板不明显，建议继续补充量化结果和投递岗位关键词。"]

    def _skill_plan(self, jd: JDAnalysis, missing: list[str]) -> list[str]:
        plan: list[str] = []
        required_missing = [skill for skill in missing if skill in jd.required_skills]
        bonus_missing = [skill for skill in missing if skill in jd.bonus_skills]
        if required_missing:
            plan.append(f"第一优先级：补齐必备技能 {', '.join(required_missing[:5])}，至少在一个项目中真实使用并写进简历。")
        if bonus_missing:
            plan.append(f"第二优先级：补齐加分技能 {', '.join(bonus_missing[:5])}，用于提高同岗位竞争力。")
        plan.append("第三优先级：为核心项目补充 GitHub、部署地址、接口文档或截图，增强可信度。")
        plan.append("第四优先级：将项目描述改成“问题-方案-技术-结果”的结构，并加入数字化结果。")
        return plan

    def _delivery_advice(self, delivery_level: str, score: ScoreBreakdown, missing: list[str]) -> list[str]:
        if delivery_level in {"强烈推荐投递", "推荐投递"}:
            return [
                "可以投递该岗位，并优先修改缺失关键词和项目表达后再投。",
                "投递时在求职意向或项目首段突出与 JD 最相关的技术栈。",
            ]
        if delivery_level == "谨慎投递":
            return [
                "建议先优化 1-2 个核心项目，再投递同类岗位。",
                f"当前最影响结果的是：{', '.join(missing[:5]) if missing else '项目表达和实践证明'}。",
            ]
        return [
            "暂不建议直接投递该岗位，先选择要求更接近当前技能栈的岗位。",
            "完成技能补强和项目改写后，再重新生成报告评估。",
        ]

    def _summary(self, score: ScoreBreakdown, job_title: str, missing: list[str], delivery_level: str) -> str:
        title = job_title or "目标岗位"
        if score.total_score >= 80:
            level = "匹配度较高"
        elif score.total_score >= 60:
            level = "具备基础匹配度"
        else:
            level = "当前匹配度偏低"
        miss = f"优先补强：{', '.join(missing[:5])}。" if missing else "关键词覆盖较完整。"
        return (
            f"你的简历与{title}{level}，推荐投递等级为“{delivery_level}”。"
            f"总分由固定公式计算：技能40%、项目30%、实习15%、教育10%、表达5%。{miss}"
        )
