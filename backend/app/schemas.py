from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class Education(BaseModel):
    school: str = ""
    major: str = ""
    degree: str = ""
    start_date: str = ""
    end_date: str = ""
    highlights: List[str] = Field(default_factory=list)


class Experience(BaseModel):
    name: str = ""
    role: str = ""
    organization: str = ""
    start_date: str = ""
    end_date: str = ""
    tech_stack: List[str] = Field(default_factory=list)
    description: List[str] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    name: str = ""
    phone: str = ""
    email: str = ""
    education: List[Education] = Field(default_factory=list)
    projects: List[Experience] = Field(default_factory=list)
    internships: List[Experience] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    self_evaluation: str = ""
    raw_text: str = ""


class JDAnalysis(BaseModel):
    job_title: str = ""
    required_skills: List[str] = Field(default_factory=list)
    bonus_skills: List[str] = Field(default_factory=list)
    education_requirement: str = ""
    project_requirements: List[str] = Field(default_factory=list)
    keyword_weights: Dict[str, float] = Field(default_factory=dict)
    raw_text: str = ""


class ScoreBreakdown(BaseModel):
    total_score: int
    skill_score: int
    project_score: int
    internship_score: int
    education_score: int
    expression_score: int


class Suggestion(BaseModel):
    category: str
    problem: str
    suggestion: str
    example: Optional[str] = None


class SentenceRewrite(BaseModel):
    original: str
    improved: str
    reason: str = ""


class CompleteReport(BaseModel):
    overall_review: str = ""
    resume_strengths: List[str] = Field(default_factory=list)
    major_weaknesses: List[str] = Field(default_factory=list)
    matched_keywords: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    project_rewrite_suggestions: List[str] = Field(default_factory=list)
    skill_improvement_plan: List[str] = Field(default_factory=list)
    delivery_advice: List[str] = Field(default_factory=list)


class MatchReport(BaseModel):
    resume: ResumeProfile
    jd: JDAnalysis
    score: ScoreBreakdown
    matched_keywords: List[str]
    missing_keywords: List[str]
    delivery_level: str = ""
    summary: str
    suggestions: List[Suggestion] = Field(default_factory=list)
    optimized_project_examples: List[str] = Field(default_factory=list)
    sentence_rewrites: List[SentenceRewrite] = Field(default_factory=list)
    complete_report: CompleteReport = Field(default_factory=CompleteReport)


class AnalyzeRequest(BaseModel):
    resume: ResumeProfile
    jd: JDAnalysis


class AppSettingsIn(BaseModel):
    model: str = ""
    base_url: str = ""
    api_key: str = ""
    theme: str = "system"
    clear_api_key: bool = False


class AppSettingsOut(BaseModel):
    model: str = ""
    base_url: str = ""
    theme: str = "system"
    has_api_key: bool = False
    api_key_masked: str = ""
