from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from dotenv import load_dotenv
from career_agent import CareerAgent, StudentProfile

load_dotenv()

app = FastAPI(
    title="AI Career Intelligence API",
    description="AI-powered career guidance using Claude and LangGraph agents",
    version="1.0.0"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize agent
career_agent = CareerAgent(api_key=os.getenv("ANTHROPIC_API_KEY"))


# Pydantic models (re-export from career_agent for convenience)
class CareerQuery(BaseModel):
    query: str
    context: Optional[StudentProfile] = None


class CareerPathResponse(BaseModel):
    recommendation: str
    reasoning: str
    action_items: list[str]
    resources: list[str]


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service": "Career Intelligence API",
        "version": "1.0.0"
    }


@app.post("/api/analyze-career-path", response_model=CareerPathResponse)
async def analyze_career_path(profile: StudentProfile):
    """
    Analyze a student's career path based on their profile.
    Uses AI agent to break down the task and provide insights.
    
    Returns:
    - recommendation: Top career path recommendation
    - reasoning: Why this path is suitable
    - action_items: Specific next steps
    - resources: Learning materials and opportunities
    """
    try:
        result = await career_agent.analyze_profile(profile)
        return CareerPathResponse(
            recommendation=result.get("top_recommendation", ""),
            reasoning=result.get("reasoning", ""),
            action_items=result.get("action_items", []),
            resources=result.get("resources", [])
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/query-career-advisor")
async def query_career_advisor(query: CareerQuery):
    """
    Ask the AI career advisor a question about career path.
    Supports both general questions and profile-specific guidance.
    Maintains conversation history for multi-turn interactions.
    
    Returns:
    - answer: Detailed response to the question
    - follow_ups: Suggested follow-up questions
    """
    try:
        result = await career_agent.answer_query(
            query.query,
            context=query.context
        )
        return {
            "answer": result["answer"],
            "follow_up_suggestions": result["follow_ups"],
            "conversation_turn": result.get("conversation_length", 1)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/roadmap-generator")
async def generate_roadmap(profile: StudentProfile):
    """
    Generate a personalized 2-year learning and placement roadmap.
    Semester-by-semester breakdown with specific milestones.
    
    Returns:
    - roadmap: Full detailed roadmap
    - milestones: Key milestones
    - semesters: Semester-wise breakdown
    - timeline: Overall timeline
    """
    try:
        result = await career_agent.generate_roadmap(profile)
        return {
            "roadmap": result["roadmap"],
            "milestones": result["milestones"],
            "semesters": result["semesters"],
            "timeline": result["timeline"],
            "last_updated": result["last_updated"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/skill-gap-analysis")
async def analyze_skill_gaps(profile: StudentProfile, target_role: str):
    """
    Perform detailed skill gap analysis for a target role.
    Identifies missing skills and provides learning paths.
    
    Query Parameters:
    - target_role: Target career role (e.g., "ML Engineer", "Full Stack Developer")
    
    Returns:
    - target_role: The role being analyzed for
    - current_skills: Skills the student already has
    - detailed_analysis: Complete gap analysis
    - learning_path: Month-by-month learning plan
    - projects: Recommended projects to build skills
    - timeline: Time to job-ready
    - difficulty: Difficulty assessment
    """
    try:
        result = await career_agent.analyze_skill_gaps(profile, target_role)
        return {
            "target_role": result["target_role"],
            "current_skills": result["current_skills"],
            "detailed_analysis": result["detailed_analysis"],
            "learning_path": result["learning_path"],
            "projects": result["projects"],
            "timeline": result["timeline"],
            "difficulty": result["difficulty"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/interview-prep")
async def generate_interview_prep(profile: StudentProfile, company: Optional[str] = None, role: Optional[str] = None):
    """
    Generate a personalized interview preparation plan.
    Covers DSA, system design, behavioral, and company-specific prep.
    
    Query Parameters:
    - company: Target company (optional, e.g., "Google", "Microsoft")
    - role: Target role (optional, e.g., "Software Engineer", "ML Engineer")
    
    Returns:
    - company: Company to prepare for
    - role: Role to prepare for
    - preparation_plan: Detailed prep plan
    - resources: Specific resources and practice platforms
    - timeline: Recommended timeline
    - difficulty: Difficulty level
    """
    try:
        result = await career_agent.generate_interview_prep(profile, company, role)
        return {
            "company": result["company"],
            "role": result["role"],
            "preparation_plan": result["preparation_plan"],
            "resources": result["resources"],
            "timeline": result["timeline"],
            "difficulty": result["difficulty"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/documentation")
async def get_documentation():
    """
    Get API documentation and example usage.
    """
    return {
        "title": "Career Intelligence API",
        "version": "1.0.0",
        "endpoints": {
            "health": {
                "method": "GET",
                "path": "/health",
                "description": "Check API health"
            },
            "analyze_career_path": {
                "method": "POST",
                "path": "/api/analyze-career-path",
                "description": "Analyze career path based on profile"
            },
            "query_advisor": {
                "method": "POST",
                "path": "/api/query-career-advisor",
                "description": "Ask career advisor questions"
            },
            "generate_roadmap": {
                "method": "POST",
                "path": "/api/roadmap-generator",
                "description": "Generate 2-year roadmap"
            },
            "skill_gaps": {
                "method": "POST",
                "path": "/api/skill-gap-analysis?target_role=...",
                "description": "Analyze skill gaps for target role"
            },
            "interview_prep": {
                "method": "POST",
                "path": "/api/interview-prep?company=...&role=...",
                "description": "Generate interview preparation plan"
            }
        }
    }


@app.on_event("startup")
async def startup_event():
    """
    Initialize on startup.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("⚠️  WARNING: ANTHROPIC_API_KEY not set in environment")
    else:
        print("✅ Career Intelligence API started successfully")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
