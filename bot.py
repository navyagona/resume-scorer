"""
ATS Telegram Bot - Hackathon Edition (Rule-Based Matching)
Stack: python-telegram-bot, PyPDF2
Logic: Matches text against a predefined technical skill list for high accuracy.
"""

import io
import os
import logging
import re
import asyncio
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    ContextTypes, filters
)
import PyPDF2
import google.generativeai as genai

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_HERE")
user_data = {}  # { user_id: {"jd": str} }

genai.configure(api_key=GEMINI_API_KEY)

# Predefined Technical Skills List
TECHNICAL_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "golang", "ruby", "rust", "php",
    "sql", "mysql", "postgresql", "mongodb", "redis", "cassandra", "oracle", "sqlite",
    "react", "angular", "vue", "next.js", "node.js", "express", "flask", "django", "fastapi",
    "aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "terraform", "ansible", "linux",
    "machine learning", "deep learning", "nlp", "computer vision", "tensorflow", "pytorch",
    "pandas", "numpy", "scikit-learn", "matplotlib", "seaborn", "keras", "spark", "hadoop",
    "rest api", "graphql", "microservices", "git", "github", "gitlab", "ci/cd", "agile", "scrum",
    "css", "html", "tailwind", "bootstrap", "flutter", "react native", "swift", "kotlin", "android", "ios",
    "data analysis", "data science", "tableau", "power bi", "excel", "cybersecurity", "testing", "pytest"
]

# ── Core Logic ────────────────────────────────────────────────────────────────

import re

def get_skills_from_text(text: str) -> set:
    """Finds which predefined technical skills exist in the text using robust regex."""
    found = set()
    # Normalize whitespace: convert all newlines/tabs/extra spaces to a single space
    clean_text = " ".join(text.lower().split())
    
    for skill in TECHNICAL_SKILLS:
        skill_esc = re.escape(skill)
        # We use a boundary that works for both words and symbols (like c++)
        # Match if skill is:
        # 1. At the start of text or preceded by a non-word char
        # 2. At the end of text or followed by a non-word char
        pattern = rf"(^|[^a-zA-Z0-9]){skill_esc}(?![a-zA-Z0-9])"
        if re.search(pattern, clean_text):
            found.add(skill)
    return found

def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract plain text from PDF bytes."""
    try:
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        return " ".join(p.extract_text() or "" for p in reader.pages).strip()
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        return ""

def generate_feedback_sync(score, matched, missing, jd_text, resume_text):
    """Synchronous call to Gemini API to generate personalized feedback."""
    model = genai.GenerativeModel("gemini-1.5-flash")
    prompt = f"""
    Act as an expert Technical Recruiter and ATS system.
    I have already calculated the rule-based ATS score for a candidate.
    
    Score: {score}/10
    Matched Skills: {matched}
    Missing Skills: {missing}
    
    Job Description:
    {jd_text}
    
    Resume:
    {resume_text}
    
    Based on this data, generate exactly THREE sections in Markdown format:
    
    📋 *RECRUITER'S RECOMMENDATIONS:*
    (Provide 4-5 numbered actionable, specific tips on how to add the missing skills using the STAR method, formatting, and branding based on their actual resume).
    
    🎯 *RECRUITER'S SUMMARY:*
    (A short personalized paragraph summarizing their fit and indicating their selection probability percentage based on the score).
    
    📄 *PROFESSIONAL ATS RESUME TEMPLATE:*
    (Provide a filled-out markdown code block of an ATS-friendly resume template incorporating their matched skills and targeting the missing ones).
    
    Return ONLY these three sections. Do not include the Score, Skills Detected, or Gaps Identified sections (I will add those myself).
    """
    response = model.generate_content(prompt)
    return response.text.strip()

async def get_gemini_feedback(score, matched, missing, jd_text, resume_text):
    """Async wrapper for the Gemini API call to prevent blocking."""
    return await asyncio.to_thread(generate_feedback_sync, score, matched, missing, jd_text, resume_text)

# ── Handlers ───────────────────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 *Rule-Based ATS Bot*\n\n"
        "1. Send the *Job Description* (Text or PDF)\n"
        "2. Upload your *Resume* (PDF)\n\n"
        "I'll match skills and give you recruiter tips!\n"
        "Use /reset to start a new analysis.",
        parse_mode="Markdown"
    )

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id in user_data:
        del user_data[user_id]
    await update.message.reply_text("🔄 *Data Reset!* Send a new Job Description (Text or PDF).", parse_mode="Markdown")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    text = update.message.text.strip()
    if len(text) < 20:
        await update.message.reply_text("⚠️ JD is too short. Please provide a real job description.")
        return
    user_data[user_id] = {"jd": text}
    await update.message.reply_text("✅ JD saved! Now upload your *Resume (PDF)*.", parse_mode="Markdown")

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    doc = update.message.document
    if not doc.file_name.lower().endswith(".pdf"):
        await update.message.reply_text("❌ Only PDF files are supported.")
        return

    logger.info(f"Received document from user {user_id}: {doc.file_name}")

    if not doc.file_name.lower().endswith(".pdf"):
        await update.message.reply_text("❌ Only PDF files are supported.")
        return

    status_msg = await update.message.reply_text("⏳ Processing document...")
    
    try:
        file = await context.bot.get_file(doc.file_id)
        file_bytes = await file.download_as_bytearray()
        extracted_text = extract_pdf_text(bytes(file_bytes))
        
        logger.info(f"Extracted {len(extracted_text)} chars from {doc.file_name}")

        if not extracted_text:
            await status_msg.edit_text("❌ Could not read PDF. Ensure it's text-based (not scanned).")
            return

        # Scenario 1: No JD yet -> Store this PDF as JD
        if user_id not in user_data or not user_data[user_id].get("jd"):
            jd_skills = get_skills_from_text(extracted_text)
            user_data[user_id] = {"jd": extracted_text}
            
            skill_list = ", ".join(sorted(list(jd_skills))) if jd_skills else "No specific technical skills detected."
            
            logger.info(f"Saved JD for user {user_id} from PDF. Skills: {skill_list}")
            
            await status_msg.edit_text(
                f"✅ *Job Description saved from PDF!*\n\n"
                f"🔍 *Skills Detected in JD:* {skill_list}\n\n"
                f"Now upload your *Resume (PDF)* for analysis.", 
                parse_mode="Markdown"
            )
            return

        # Scenario 2: JD exists -> Treat this PDF as Resume and Analyze
        logger.info(f"Analyzing resume for user {user_id}")
        resume_text = extracted_text
        jd_text = user_data[user_id]["jd"]
        
        jd_skills = get_skills_from_text(jd_text)
        resume_skills = get_skills_from_text(resume_text)

        if not jd_skills:
            await status_msg.edit_text("⚠️ No specific technical skills found in the JD. Try a more detailed JD or upload a different one.")
            return

        matched = jd_skills & resume_skills
        missing = sorted(list(jd_skills - resume_skills))
        
        score = (len(matched) / len(jd_skills)) * 10
        
        # Determine match level
        if score >= 7:
            badge = "🟢 Strong Match"
        elif score >= 4:
            badge = "🟡 Moderate Match"
        else:
            badge = "🔴 Weak Match"

        # Result Output Construction
        skills_detected = ", ".join(sorted(list(matched))) or "None"
        gaps_identified = ", ".join(missing) or "None"
        
        # Try Hybrid Approach: Use LLM for advanced feedback
        try:
            await status_msg.edit_text("⏳ Generating AI recruiter feedback...")
            ai_feedback = await get_gemini_feedback(score, list(matched), missing, jd_text, resume_text)
            
            res = (
                f"📊 *ATS Score:* `{score:.1f}/10`  {badge}\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"✅ *SKILLS DETECTED:*\n{skills_detected}\n\n"
                f"❌ *GAPS IDENTIFIED:*\n{gaps_identified}\n\n"
                f"{ai_feedback}"
            )
            await status_msg.edit_text(res, parse_mode="Markdown")
            return
            
        except Exception as e:
            logger.error(f"Gemini API failed, falling back to rule-based logic: {e}")
            # --- FALLBACK LOGIC ---
            # Selection Probability Logic
            prob = int(score * 10)
            if prob >= 80:
                prob_msg = f"🔥 *High Chance ({prob}%)* - You're a top-tier candidate! Minor tweaks will seal the deal."
            elif prob >= 50:
                prob_msg = f"⚖️ *Average Chance ({prob}%)* - You have the core skills, but need to bridge specific gaps to stand out."
            else:
                prob_msg = f"⚠️ *Low Chance ({prob}%)* - Significant misalignment. Follow the tips below to pivot your resume."
    
            # Recruiter's Recommendations
            rec_1 = f"1. Keyword Alignment: Add `{missing[0] if missing else '[No Gaps]'}` to your 'Core Competencies' section immediately."
            rec_2 = f"2. Impact Bullet Points: For your projects, use the STAR method. e.g., 'Implemented {list(matched)[0] if matched else '[Skill]'} to reduce latency by 20% '."
            rec_3 = "3. Formatting: Use a single-column layout for ATS. Avoid complex headers or graphics that confuse scanners."
            rec_4 = f"4. Evidence: Don't just list skills. Briefly describe HOW you used {list(matched)[1] if len(matched) > 1 else (list(matched)[0] if matched else '[Skill]')} in a real-world scenario."
            rec_5 = "5. Professional Branding: Ensure your summary clearly states your current role and your goal for this specific job."
    
            # Professional Summary
            summary = (
                f"🎯 *RECRUITER'S SUMMARY:*\n"
                f"You have a solid foundation in `{list(matched)[0] if matched else 'Development'}`, but the hiring team is specifically "
                f"looking for `{missing[0] if missing else 'more depth'}`. If you incorporate the missing skills into your projects "
                f"and quantify your achievements, your selection probability will likely jump by 30-40%.\n\n"
                f"Ready to get hired? Update your resume using the template below! 👇"
            )
    
            # Resume Template (Populated)
            template = (
                "📄 PROFESSIONAL ATS RESUME TEMPLATE:\n"
                "```\n"
                "CONTACT INFORMATION\n"
                "[Name] | [Phone] | [Email] | [LinkedIn/GitHub]\n\n"
                "SUMMARY\n"
                f"Results-driven Developer with expertise in {', '.join(list(matched)[:3]) if matched else '[Skills]'}.\n"
                f"Seeking to leverage {missing[0] if missing else '[Goal Skill]'} to drive [Goal].\n\n"
                "TECHNICAL SKILLS\n"
                f"Languages: {', '.join([s for s in matched if s in ['python', 'java', 'javascript', 'c++', 'c#', 'golang', 'ruby', 'rust']]) or '[Languages]'}\n"
                f"Tools: {', '.join([s for s in matched if s in ['docker', 'kubernetes', 'jenkins', 'git', 'aws', 'azure', 'gcp']]) or '[Tools]'}\n\n"
                "WORK EXPERIENCE\n"
                "[Role Name] - [Company] ([Date])\n"
                "• Accomplished [X] by implementing [Skill] resulting in [Y]%\n"
                f"• Led development of [Project] using {', '.join(list(matched)[:2]) if matched else '[Skills]'}\n\n"
                "PROJECTS\n"
                "[Project Name]\n"
                f"• Built [Purpose] with {', '.join(list(matched)[-2:]) if matched else '[Skills]'}\n"
                "```"
            )
    
            res = (
                f"📊 *ATS Score:* `{score:.1f}/10`  {badge}\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"{prob_msg}\n\n"
                f"✅ *SKILLS DETECTED:*\n{skills_detected}\n\n"
                f"❌ *GAPS IDENTIFIED:*\n{gaps_identified}\n\n"
                f"📋 *RECRUITER'S RECOMMENDATIONS:*\n"
                f"{rec_1}\n{rec_2}\n{rec_3}\n{rec_4}\n{rec_5}\n\n"
                f"{summary}\n\n"
                f"{template}"
            )
            
            await status_msg.edit_text(res, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Error: {e}")
        await status_msg.edit_text("❌ Something went wrong.")

# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    
    logger.info("Bot is running (Rule-Based Matcher)...")
    app.run_polling()

if __name__ == "__main__":
    main()
