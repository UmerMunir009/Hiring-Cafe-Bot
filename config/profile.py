import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PROFILE = {
    "first_name":   "Shelton",
    "last_name":    "Powell",
    "full_name":    "Shelton Powell",
    "email":        "shelton319b@outlook.com",
    "phone":        "(636) 252-0712",
    "linkedin":     "https://www.linkedin.com/in/shelton-powell-0b9594369",
    "github":       "",
    "portfolio":    "",
    "address":      "6802 Poppy Drive",
    "city":         "Fort Worth",
    "state":        "TX",
    "state_full":   "Texas",
    "zip":          "76137",
    "country":      "United States",
    "full_address": "6802 Poppy Drive, Fort Worth, TX 76137",
    "work_authorization":   "US Citizen",
    "requires_sponsorship": "No",
    "expected_salary":      "80000",
    "availability":         "2 weeks",
    "years_experience":     "5",
}

BASE_CV = {
    "summary": (
        "Results-driven full-stack software engineer with 5+ years of experience at NVIDIA "
        "building scalable, high-performance applications and APIs. Proficient in JavaScript, "
        "TypeScript, React, Node.js, Python, and cloud technologies. Passionate about clean "
        "architecture, system design, and delivering impactful products at scale."
    ),
    "experience": [
        {
            "title":    "Senior Full Stack Engineer",
            "company":  "NVIDIA",
            "duration": "Jan 2022 – Present",
            "bullets": [
                "Built and maintained 10+ production microservices using Node.js and Express, handling 1M+ daily requests with 99.9% uptime.",
                "Developed React/TypeScript frontends with Redux state management and 95%+ test coverage.",
                "Reduced API response time by 40% through Redis caching and PostgreSQL query optimization.",
                "Led migration from monolithic architecture to microservices for 3 core product modules.",
                "Collaborated with cross-functional teams in Agile sprints to deliver features on schedule.",
            ],
        },
        {
            "title":    "Full Stack Developer",
            "company":  "NVIDIA",
            "duration": "Jun 2020 – Dec 2021",
            "bullets": [
                "Developed RESTful APIs and GraphQL endpoints consumed by web and mobile clients.",
                "Built real-time features using WebSockets and Socket.IO for a live collaboration tool.",
                "Implemented CI/CD pipelines using GitHub Actions, reducing deployment time by 60%.",
                "Designed and optimized data models using PostgreSQL and MongoDB.",
            ],
        },
        {
            "title":    "Junior Software Engineer",
            "company":  "NVIDIA",
            "duration": "Aug 2019 – May 2020",
            "bullets": [
                "Built responsive UIs using React and TailwindCSS for internal SaaS tools.",
                "Integrated third-party APIs including Stripe, Twilio, and SendGrid.",
                "Wrote unit and integration tests using Jest and React Testing Library.",
            ],
        },
    ],
    "education": {
        "degree":     "Bachelor of Science in Computer Science",
        "university": "University of Texas at Arlington",
        "graduation": "May 2019",
        "gpa":        "3.7/4.0",
    },
    "skills": {
        "languages":   ["JavaScript", "TypeScript", "Python", "SQL"],
        "frontend":    ["React", "Next.js", "Vue.js", "TailwindCSS", "HTML/CSS"],
        "backend":     ["Node.js", "Express", "FastAPI", "GraphQL", "REST APIs"],
        "databases":   ["PostgreSQL", "MongoDB", "Redis", "MySQL"],
        "cloud":       ["AWS (EC2, S3, Lambda, RDS)", "Docker", "Kubernetes", "CI/CD"],
        "tools":       ["Git", "GitHub", "Jira", "Postman", "Linux"],
    },
    "projects": [
        {
            "name":        "CloudTask — Project Management SaaS",
            "description": "Full-stack SaaS platform with real-time collaboration, role-based access control, and Stripe billing. Built with React, Node.js, PostgreSQL, and Socket.IO.",
        },
        {
            "name":        "DataPipe — ETL Automation Tool",
            "description": "Python-based ETL pipeline that processes 500K+ records/day from multiple data sources into a PostgreSQL warehouse with automated alerting.",
        },
    ],
    "certifications": [
        "AWS Certified Developer – Associate",
        "MongoDB Certified Developer",
    ],
}
