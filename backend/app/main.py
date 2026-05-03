from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import clear_reports, get_report, init_db, list_report_summaries, save_report_summary
from app.schemas import (
    AnalyzeRequest,
    AppSettingsIn,
    AppSettingsOut,
    JDAnalysis,
    MatchReport,
    ResumeProfile,
)
from app.services.ai_client import AIClient
from app.services.jd_analyzer import JDAnalyzer
from app.services.resume_parser import parse_resume_file
from app.services.resume_structurer import ResumeStructurer
from app.services.scorer import ResumeScorer
from app.services.settings_store import load_settings, public_settings, save_settings


BASE_DIR = Path(__file__).resolve().parents[1]
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="AI Resume Optimizer",
    description="面向大学生的 AI 求职简历优化与岗位匹配系统",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

ai_client = AIClient()
resume_structurer = ResumeStructurer(ai_client)
jd_analyzer = JDAnalyzer(ai_client)
scorer = ResumeScorer(ai_client)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def index():
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(index_file)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ai_enabled": ai_client.enabled,
        "model": ai_client.model,
        "base_url": ai_client.base_url,
    }


@app.get("/api/settings", response_model=AppSettingsOut)
def get_settings():
    return public_settings()


@app.post("/api/settings", response_model=AppSettingsOut)
def update_settings(settings: AppSettingsIn):
    current = load_settings()
    payload = {
        "model": settings.model.strip() or current.get("model", ""),
        "base_url": settings.base_url.strip() or current.get("base_url", ""),
        "theme": settings.theme if settings.theme in {"system", "light", "dark"} else "system",
    }
    if settings.clear_api_key:
        payload["api_key"] = ""
    elif settings.api_key.strip():
        payload["api_key"] = settings.api_key.strip()
    save_settings(payload)
    ai_client.reload()
    return public_settings()


@app.get("/api/reports")
def reports(limit: int = 20):
    limit = max(1, min(limit, 100))
    return {"items": list_report_summaries(limit)}


@app.delete("/api/reports")
def delete_reports():
    return {"deleted": clear_reports()}


@app.get("/api/reports/{report_id}")
def report_detail(report_id: int):
    report = get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在或不是新版本完整报告")
    return report


@app.post("/api/resume/parse", response_model=ResumeProfile)
async def parse_resume(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="请上传 PDF 或 Word 简历")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".pdf", ".docx", ".doc"}:
        raise HTTPException(status_code=400, detail="仅支持 PDF / Word 文件")

    raw = await file.read()
    text = parse_resume_file(raw, suffix)
    if not text.strip():
        raise HTTPException(status_code=400, detail="未能从文件中提取文本")

    return resume_structurer.structure(text)


@app.post("/api/resume/parse-text", response_model=ResumeProfile)
async def parse_resume_text(resume_text: str = Form(...)):
    if len(resume_text.strip()) < 10:
        raise HTTPException(status_code=400, detail="简历文本太短")
    return resume_structurer.structure(resume_text)


@app.post("/api/jd/analyze", response_model=JDAnalysis)
async def analyze_jd(jd_text: str = Form(...)):
    if len(jd_text.strip()) < 20:
        raise HTTPException(status_code=400, detail="岗位 JD 内容太短")
    return jd_analyzer.analyze(jd_text)


@app.post("/api/analyze", response_model=MatchReport)
async def analyze(request: AnalyzeRequest):
    report = scorer.analyze(request.resume, request.jd)
    save_report_summary(report.model_dump())
    return report


@app.post("/api/demo", response_model=MatchReport)
async def demo(
    resume_text: Optional[str] = Form(None),
    jd_text: Optional[str] = Form(None),
):
    if not resume_text or not jd_text:
        raise HTTPException(status_code=400, detail="请提供简历文本和 JD 文本")
    resume = resume_structurer.structure(resume_text)
    jd = jd_analyzer.analyze(jd_text)
    report = scorer.analyze(resume, jd)
    save_report_summary(report.model_dump())
    return report
