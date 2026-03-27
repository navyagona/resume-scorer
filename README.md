# 🤖 ATS Resume Analysis Telegram Bot (Hybrid Edition)

A high-performance Telegram bot designed for hackathons. It uses strict rule-based logic for **100% accurate skill matching** and the **Google Gemini API** to generate personalized recruiter feedback and resume templates.

## 🚀 Features
- ✅ **Strict Skill Detection**: Rule-based Engine identifies 70+ technical skills (Python, AWS, React, etc.).
- ❌ **Gap Analysis**: Highlights missing keywords required by the job.
- 🎯 **Selection Probability**: Calculates your chances of getting hired based on strict matching.
- 🧠 **AI Recruiter Insights**: Gemini API generates actionable tips for resume improvement based on identified gaps.
- 📄 **ATS Template**: AI generates a professional resume template populated with your skills.
- 🛡️ **Ironclad Fallback**: Pure Python fallback ensures the bot NEVER crashes during demos, even if the API rate limits.

## 🛠️ Tech Stack
- **`python-telegram-bot`**: Async Telegram framework.
- **`PyPDF2`**: Robust PDF text extraction.
- **`google-generativeai`**: Google Gemini API for natural language insights.
- **`python-dotenv`**: Secure environment variable management.

## 📥 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/navyagona/resume-scorer.git
   cd resume-scorer
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the root directory and add your API keys:
   ```env
   TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

4. **Run the bot:**
   ```bash
   python bot.py
   ```

## 📝 Approach
We built a specialized **Hybrid ATS bot**. By combining a curated list of technical skills and advanced regex with the generative power of Google Gemini, the bot provides highly accurate feedback that mirrors real-world recruitment logic without suffering from AI hallucination on exact skill matching.
