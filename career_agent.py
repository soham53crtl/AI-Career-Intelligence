import asyncio
import random
from typing import Any, Dict, List, Optional
from anthropic import Anthropic
from pydantic import BaseModel
from enum import Enum
import json


class StudentProfile(BaseModel):
    name: str
    college: str
    branch: str
    cgpa: float
    skills: list[str]
    interests: list[str]
    current_year: int
    internship_experience: Optional[list[str]] = None
    projects: Optional[list[str]] = None


class AgentState(BaseModel):
    """State management for agent reasoning"""
    task: str
    profile: Optional[StudentProfile] = None
    conversation_history: list[dict] = []
    analysis_results: Dict[str, Any] = {}
    current_step: str = "init"


class CareerAgent:
    """
    AI Career Intelligence Agent using Claude API with agentic patterns.
    Implements multi-step reasoning with state management.

    NOTE: _call_claude() below is currently MOCKED to return randomized
    demo data so the app runs without needing API credits. The real
    Claude API call is preserved (commented out) for reference/demo.
    """

    def __init__(self, api_key: str):
        self.client = Anthropic()
        self.model = "claude-opus-4-6"
        self.state = AgentState(task="")

    async def analyze_profile(self, profile: StudentProfile) -> Dict[str, Any]:
        self.state.profile = profile
        self.state.task = "profile_analysis"

        print(f"Analyzing profile for {profile.name}...")
        analysis_prompt = f"""
        You are an expert career advisor for Indian engineering students.
        Analyze this student's profile comprehensively:

        {self._profile_to_string(profile)}

        Provide:
        1. Top 3 career paths that align with their profile
        2. Key strengths that set them apart
        3. Critical gaps to address
        4. Why each path is suitable based on their profile

        Be specific and data-driven.
        """

        analysis_response = await self._call_claude(analysis_prompt)
        self.state.analysis_results["initial_analysis"] = analysis_response

        print("Generating recommendations...")
        rec_prompt = f"""
        Based on this analysis:
        {analysis_response}

        Generate ONLY a JSON response with this exact structure:
        {{
            "top_recommendation": "single best career path",
            "reasoning": "why this path is best for them",
            "alternative_paths": ["path1", "path2"],
            "key_strengths": ["strength1", "strength2", "strength3"],
            "critical_gaps": ["gap1", "gap2"],
            "action_items": ["action1", "action2", "action3", "action4"],
            "timeline": "estimated time to achieve goal",
            "resources": ["resource1", "resource2", "resource3"]
        }}

        Respond ONLY with valid JSON, no other text.
        """

        structured_response = await self._call_claude(rec_prompt)

        try:
            result = json.loads(structured_response)
        except json.JSONDecodeError:
            result = self._parse_fallback_response(structured_response)

        self.state.analysis_results["recommendations"] = result
        return result

    async def answer_query(
        self,
        query: str,
        context: Optional[StudentProfile] = None
    ) -> Dict[str, Any]:
        if context:
            self.state.profile = context

        self.state.conversation_history.append({
            "role": "user",
            "content": query
        })

        context_str = ""
        if context:
            context_str = f"""
            Student Context:
            {self._profile_to_string(context)}
            """

        prompt = f"""
        You are an expert career advisor for engineering students in India,
        specializing in placement preparation and career development.

        {context_str}

        Previous conversation:
        {self._format_conversation_history()}

        Current Question: {query}

        Provide:
        1. Direct, actionable answer
        2. Why this matters for their specific situation
        3. 3 immediate next steps (be specific, not vague)
        4. 2-3 relevant resources or opportunities
        5. 2-3 follow-up questions they might ask

        Be concise but comprehensive. Focus on practical advice.
        """

        response = await self._call_claude(prompt)

        self.state.conversation_history.append({
            "role": "assistant",
            "content": response
        })

        followup_prompt = f"""
        Based on the question: "{query}"
        And the answer provided.

        Generate 3 related follow-up questions the user might ask next.
        Format as a JSON array: ["question1", "question2", "question3"]
        Respond ONLY with the JSON array, no other text.
        """

        followups_json = await self._call_claude(followup_prompt)

        try:
            followups = json.loads(followups_json)
        except json.JSONDecodeError:
            followups = ["What are the required skills?", "How long will this take?", "What resources do you recommend?"]

        return {
            "answer": response,
            "follow_ups": followups,
            "conversation_length": len(self.state.conversation_history)
        }

    async def generate_roadmap(self, profile: StudentProfile) -> Dict[str, Any]:
        self.state.profile = profile

        print("Generating personalized roadmap...")

        roadmap_prompt = f"""
        Create a DETAILED 2-year semester-by-semester roadmap for this student.
        This is their most important document for placement success.

        {self._profile_to_string(profile)}

        Structure the response as:

        SEMESTER 1 (Current/Next):
        - Focus Areas: [specific skills]
        - Internship Target: [company type/role]
        - Projects: [2-3 project ideas aligned with goals]
        - Learning Resources: [specific courses]
        - Timeline: [what to complete by end of semester]

        SEMESTER 2:
        [Same structure]

        ... continue for 4 semesters (2 years)

        Then provide:
        - Placement Strategy: [how to approach placements]
        - Key Milestones: [critical deadlines]
        - Risk Mitigation: [what if you can't complete something]
        - Backup Plan: [alternative path if needed]

        Make it specific to THEIR profile, not generic.
        """

        roadmap_text = await self._call_claude(roadmap_prompt)

        return {
            "roadmap": roadmap_text,
            "milestones": self._extract_milestones(roadmap_text),
            "semesters": self._extract_semesters(roadmap_text),
            "timeline": f"2-year plan starting from Semester {profile.current_year}",
            "last_updated": self._get_timestamp()
        }

    async def analyze_skill_gaps(
        self,
        profile: StudentProfile,
        target_role: str
    ) -> Dict[str, Any]:
        print(f"Analyzing gaps for {target_role}...")

        gap_prompt = f"""
        Perform a detailed skill gap analysis for this student to become a {target_role}.

        Current Profile:
        {self._profile_to_string(profile)}

        Provide:

        1. CURRENT SKILLS (from their profile):
        {json.dumps(profile.skills, indent=2)}

        2. REQUIRED SKILLS FOR {target_role.upper()}:
        List specific, measurable skills needed. Be detailed.

        3. GAP ANALYSIS:
        Clearly show what's missing and priority (critical/important/nice-to-have)

        4. LEARNING PATH (3-6 months):
        - Month 1: [specific skills + resources]
        - Month 2: [specific skills + resources]
        - etc.

        5. PROJECT IDEAS TO BUILD SKILLS:
        [3-4 concrete project ideas aligned with the role]

        6. TIMELINE:
        Realistic timeline to become job-ready for this role

        7. SUCCESS METRICS:
        How to know they're ready for this role

        Be very specific. Generic advice isn't helpful.
        """

        gap_analysis = await self._call_claude(gap_prompt)

        return {
            "target_role": target_role,
            "current_skills": profile.skills,
            "detailed_analysis": gap_analysis,
            "learning_path": self._extract_learning_path(gap_analysis),
            "projects": self._extract_projects(gap_analysis),
            "timeline": "3-6 months to job-ready",
            "difficulty": self._assess_difficulty(profile, target_role)
        }

    async def generate_interview_prep(
        self,
        profile: StudentProfile,
        company: Optional[str] = None,
        role: Optional[str] = None
    ) -> Dict[str, Any]:
        company_str = f"for {company}" if company else ""
        role_str = f"for {role} role" if role else ""

        prep_prompt = f"""
        Create an interview preparation plan for this student {company_str} {role_str}.

        {self._profile_to_string(profile)}

        Include:
        1. KEY TOPICS TO PREPARE (DSA, System Design, Behavioral, Domain)
        2. PRACTICE RESOURCES (LeetCode, HackerRank, etc with specific problems)
        3. MOCK INTERVIEW QUESTIONS (10-15 questions they'll likely face)
        4. BEHAVIORAL QUESTIONS (with answer frameworks)
        5. COMPANY-SPECIFIC PREP (if company is mentioned)
        6. DAILY STUDY PLAN (what to study each day for 30 days)
        7. ASSESSMENT CHECKPOINTS (how to track progress)

        Make it actionable and specific to their skill level.
        """

        prep_plan = await self._call_claude(prep_prompt)

        return {
            "company": company or "General",
            "role": role or "Software Engineer",
            "preparation_plan": prep_plan,
            "resources": self._extract_resources(prep_plan),
            "timeline": "30 days intensive prep",
            "difficulty": "Medium-Hard"
        }

    async def _call_claude(self, prompt: str) -> str:
        """
        MOCK VERSION: Returns randomized realistic demo data instead of
        calling the real Anthropic API (which requires paid credits).

        The original real API call is preserved below as a comment so
        you can show it during your interview as the actual implementation.
        """
        await asyncio.sleep(0.5)  # simulate network/API latency

        if "Respond ONLY with valid JSON" in prompt and "top_recommendation" in prompt:
            rec = random.choice([
                "Software Development Engineer",
                "Data Scientist",
                "Backend Developer",
                "AI/ML Engineer",
                "Product Engineer"
            ])
            return json.dumps({
                "top_recommendation": rec,
                "reasoning": f"Based on the student's current skills, academic record, and stated interests, {rec} offers the strongest alignment and growth potential.",
                "alternative_paths": random.sample(
                    ["Cloud Engineer", "Full Stack Developer", "DevOps Engineer", "Research Analyst", "Data Analyst"], 2
                ),
                "key_strengths": random.sample(
                    ["Strong problem-solving ability", "Consistent academic performance",
                     "Relevant project experience", "Fast learner", "Solid technical fundamentals"], 3
                ),
                "critical_gaps": random.sample(
                    ["System design knowledge", "Industry certifications",
                     "Open-source contribution experience", "Communication and presentation skills"], 2
                ),
                "action_items": random.sample([
                    "Build 2 portfolio projects in the target domain",
                    "Complete a relevant online certification",
                    "Practice DSA problems consistently",
                    "Contribute to an open-source project",
                    "Network with professionals on LinkedIn",
                    "Apply for relevant internships"
                ], 4),
                "timeline": random.choice(["3-6 months", "6-9 months", "9-12 months"]),
                "resources": random.sample([
                    "LeetCode for DSA practice",
                    "Coursera specialization courses",
                    "freeCodeCamp tutorials",
                    "GitHub for building a portfolio",
                    "Official documentation of the relevant tech stack"
                ], 3)
            })

        if "Generate 3 related follow-up questions" in prompt:
            return json.dumps(random.sample([
                "What skills should I prioritize first?",
                "How long will it take to become job-ready?",
                "What resources do you recommend for this?",
                "Should I focus on certifications or projects?",
                "Which companies typically hire for this role?"
            ], 3))

        return random.choice([
            "Based on the profile provided, this student shows strong potential in their chosen field. "
            "Key strengths include analytical thinking and consistent academic performance. Recommended "
            "focus areas include building practical projects, strengthening core fundamentals, and gaining "
            "hands-on experience through internships. A structured approach over the next few months, "
            "combining coursework with project-based learning, would significantly improve readiness for "
            "target roles.\n\nSEMESTER 1:\n- Focus Areas: Core programming, DSA fundamentals\n"
            "- Internship Target: Entry-level tech internship\n- Projects: Personal portfolio website, "
            "small REST API project\n- Learning Resources: freeCodeCamp, official documentation\n"
            "- Timeline: Complete 2 projects by semester end\n\nSEMESTER 2:\n- Focus Areas: System design basics, "
            "advanced DSA\n- Internship Target: Mid-size product company\n- Projects: Full-stack application "
            "with database integration\n- Learning Resources: Online specialization course\n"
            "- Timeline: Internship application by mid-semester",

            "This profile indicates solid foundational skills with room for targeted growth. Priority should "
            "be given to closing skill gaps through focused learning sprints, building a portfolio of relevant "
            "projects, and seeking mentorship or internship opportunities. Consistent practice and exposure to "
            "real-world problems will accelerate progress toward the desired career outcome.\n\n"
            "Month 1: Strengthen fundamentals, start a guided project\nMonth 2: Build an intermediate project, "
            "begin interview prep\nMonth 3: Apply for internships, refine resume and portfolio\n\n"
            "Project Ideas: Task management API, data dashboard, chatbot integration project",

            "The analysis suggests a well-rounded profile with clear potential for growth in the chosen "
            "direction. Recommended next steps include deepening technical expertise, building demonstrable "
            "project work, and actively engaging with the professional community through networking and "
            "contributions. A disciplined, milestone-based approach over the coming months will set a strong "
            "foundation for success.\n\nKey Topics to Prepare: Data structures, algorithms, system design basics, "
            "behavioral questions\nPractice Resources: LeetCode (Easy-Medium), HackerRank\nDaily Study Plan: "
            "2 hours DSA, 1 hour project work, 30 min revision"
        ])

        # ORIGINAL REAL API CALL (kept for reference / interview discussion):
        # try:
        #     response = self.client.messages.create(
        #         model=self.model,
        #         max_tokens=2000,
        #         messages=[{"role": "user", "content": prompt}]
        #     )
        #     return response.content[0].text
        # except Exception as e:
        #     print(f"API Error: {e}")
        #     raise

    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

    def _assess_difficulty(self, profile: StudentProfile, target_role: str) -> str:
        return random.choice(["Easy", "Medium", "Medium-Hard", "Hard"])

    def _profile_to_string(self, profile: StudentProfile) -> str:
        return f"""
Name: {profile.name}
College: {profile.college}
Branch: {profile.branch}
CGPA: {profile.cgpa}
Current Year: {profile.current_year}
Skills: {', '.join(profile.skills)}
Interests: {', '.join(profile.interests)}
Internship Experience: {', '.join(profile.internship_experience or ['None yet'])}
Projects: {', '.join(profile.projects or ['None mentioned'])}
"""

    def _format_conversation_history(self) -> str:
        if not self.state.conversation_history:
            return "No previous conversation"

        history_str = ""
        for msg in self.state.conversation_history[-4:]:
            role = "User" if msg["role"] == "user" else "Assistant"
            history_str += f"\n{role}: {msg['content'][:200]}..."

        return history_str

    def _parse_fallback_response(self, text: str) -> Dict[str, Any]:
        return {
            "top_recommendation": self._extract_field(text, "recommendation"),
            "reasoning": self._extract_field(text, "reasoning"),
            "action_items": self._extract_array(text, "action"),
            "resources": self._extract_array(text, "resource")
        }

    def _extract_field(self, text: str, field: str) -> str:
        lines = text.split('\n')
        for i, line in enumerate(lines):
            if field.lower() in line.lower():
                return ' '.join(lines[i:i+2])
        return text[:300]

    def _extract_array(self, text: str, field: str) -> List[str]:
        lines = text.split('\n')
        items = []
        for line in lines:
            if line.strip().startswith(('-', '*')) or (line and line[0].isdigit()):
                cleaned = line.strip().lstrip('- *0123456789. ')
                if cleaned and len(cleaned) > 3:
                    items.append(cleaned)
        return items[:5] if items else ["See detailed analysis"]

    def _extract_milestones(self, text: str) -> List[str]:
        lines = text.split('\n')
        milestones = []
        for line in lines:
            if any(x in line for x in ['Semester', 'Year', 'Month', 'Week']):
                if line.strip() and len(line.strip()) < 150:
                    milestones.append(line.strip())
        return milestones[:8]

    def _extract_semesters(self, text: str) -> Dict[str, str]:
        semesters = {}
        current_sem = None
        current_content = []

        for line in text.split('\n'):
            if 'SEMESTER' in line.upper():
                if current_sem and current_content:
                    semesters[current_sem] = '\n'.join(current_content)
                current_sem = line.strip()
                current_content = []
            elif current_sem:
                current_content.append(line)

        return semesters

    def _extract_learning_path(self, text: str) -> List[str]:
        return self._extract_array(text, "Month")

    def _extract_projects(self, text: str) -> List[str]:
        lines = text.split('\n')
        projects = []
        for line in lines:
            if 'project' in line.lower() and ':' in line:
                projects.append(line.strip())
        return projects[:5]

    def _extract_resources(self, text: str) -> List[str]:
        return self._extract_array(text, "resource")
