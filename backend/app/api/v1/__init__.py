"""
ThemeMath Backend - API v1 Router
"""
from fastapi import APIRouter

from app.api.v1 import auth, campaigns, questions, posters, qr, students, submissions, analytics, settings, ai, themes

api_router = APIRouter()

# Auth routes
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# Campaign routes
api_router.include_router(campaigns.router, prefix="/campaigns", tags=["Campaigns"])

# Question routes
api_router.include_router(questions.router, prefix="/questions", tags=["Questions"])

# Theme routes
api_router.include_router(themes.router, prefix="/themes", tags=["Themes"])

# Poster routes
api_router.include_router(posters.router, prefix="/posters", tags=["Posters"])

# QR Code routes
api_router.include_router(qr.router, prefix="/qr", tags=["QR Codes"])

# Student routes
api_router.include_router(students.router, prefix="/student", tags=["Student"])

# Submission routes
api_router.include_router(submissions.router, prefix="/submissions", tags=["Submissions"])

# Analytics routes
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])

# AI Configuration routes
api_router.include_router(ai.router, prefix="/ai", tags=["AI Configuration"])

# System Settings routes
api_router.include_router(settings.router, prefix="/settings", tags=["System Settings"])