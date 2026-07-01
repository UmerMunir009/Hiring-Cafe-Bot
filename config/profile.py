import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── Shelton Powell ─────────────────────────────────────────────
PROFILE = {
    "first_name":   "Shelton",
    "last_name":    "Powell",
    "full_name":    "Shelton Powell",
    "email":        "shelton319b@outlook.com",
    "phone":        "(636) 252-0712",
    "linkedin":     "",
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
    "years_experience":     "12",
}

BASE_CV = {
    "summary": [
        "Senior Full Stack Software Engineer with 12+ years of experience building scalable enterprise applications, APIs, and cloud infrastructure across NVIDIA and earlier roles.",
        "Deep expertise in JavaScript, TypeScript, Python, React, Node.js, and distributed systems supporting high-availability production workloads.",
        "Proven track record improving system performance, reducing latency, and delivering production-ready features in Agile cross-functional environments.",
        "Experienced designing secure backend services, real-time data pipelines, and cloud platforms aligned with business and compliance requirements.",
    ],
    "experience": [
        {
            "title":    "Senior Full Stack Engineer",
            "company":  "NVIDIA",
            "duration": "Jan 2020 – Present",
            "location": "Remote",
            "bullets": [
                "Designed and managed 10+ production microservices using Node.js and Express, handling 1M+ daily requests with 99.9% uptime.",
                "Developed React/TypeScript frontends with Redux state management and 95%+ test coverage using Jest and React Testing Library.",
                "Reduced API response time by 40% through Redis caching strategies and PostgreSQL query optimization.",
                "Led migration from monolithic architecture to microservices for 3 core product modules, improving deployment independence.",
                "Implemented monitoring and observability frameworks using Datadog and Prometheus supporting rapid incident detection.",
                "Collaborated with cross-functional Agile teams to translate business requirements into scalable technical solutions.",
                "Designed RESTful and GraphQL API contracts consumed by web and mobile clients across multiple product lines.",
            ],
        },
        {
            "title":    "Full Stack Developer",
            "company":  "NVIDIA",
            "duration": "Jul 2013 – Dec 2019",
            "location": "Remote",
            "bullets": [
                "Developed RESTful APIs and GraphQL endpoints supporting enterprise workflow automation and platform integrations.",
                "Built real-time collaboration features using WebSockets and Socket.IO enabling live multi-user synchronization at scale.",
                "Implemented CI/CD pipelines using GitHub Actions, reducing deployment time by 60% across staging and production environments.",
                "Designed and optimized PostgreSQL and MongoDB data models supporting structured data processing and backend reliability.",
                "Built reusable React component libraries improving developer productivity and design consistency.",
                "Developed monitoring, logging, and alerting capabilities supporting production operations and system health management.",
            ],
        },
        {
            "title":    "Junior Software Engineer",
            "company":  "Stealth Mode Startup",
            "duration": "Jan 2012 – Jun 2013",
            "location": "Remote",
            "bullets": [
                "Built responsive UIs using modern frontend frameworks for internal SaaS tools used by business analysts.",
                "Integrated third-party APIs including payment gateways and notification services into production workflows.",
                "Wrote unit and integration tests achieving 90%+ coverage across critical application paths.",
                "Collaborated with senior engineers on architecture decisions and code reviews.",
            ],
        },
    ],
    "education": {
        "degree":     "Bachelor's Degree – Computer Science",
        "discipline": "Computer Science",
        "university": "The University of Texas at Dallas",
        "graduation": "2007 – 2011",
        "location":   "Dallas, TX",
    },
    "skills": {
        "Languages":      ["JavaScript (ES6+)", "TypeScript", "Python", "SQL", "Bash"],
        "Frontend":       ["React", "Next.js", "Vue.js", "TailwindCSS", "Redux", "HTML/CSS"],
        "Backend":        ["Node.js", "Express", "FastAPI", "GraphQL", "REST APIs", "WebSockets"],
        "Databases":      ["PostgreSQL", "MongoDB", "Redis", "MySQL"],
        "Cloud & DevOps": ["AWS (EC2, S3, Lambda, RDS)", "Docker", "Kubernetes", "GitHub Actions", "CI/CD"],
        "Monitoring":     ["Datadog", "Prometheus", "Grafana", "ELK Stack"],
        "Tools":          ["Git", "GitHub", "Jira", "Postman", "Linux", "Agile / Scrum"],
    },
    "projects": [
        {
            "name":        "CloudTask — Project Management SaaS",
            "description": "Full-stack SaaS platform with real-time collaboration, role-based access control, and Stripe billing. Built with React, Node.js, PostgreSQL, and Socket.IO.",
        },
        {
            "name":        "DataPipe — ETL Automation Tool",
            "description": "Python-based ETL pipeline processing 500K+ records/day from multiple sources into a PostgreSQL warehouse with automated alerting.",
        },
    ],
    "certifications": [
        "AWS Certified Developer – Associate",
        "MongoDB Certified Developer",
    ],
}

# ── James Smith ────────────────────────────────────────────────
PROFILE_JAMES = {
    "first_name":   "James",
    "last_name":    "Smith",
    "full_name":    "James Smith",
    "email":        "james90531@outlook.com",
    "phone":        "(573) 255-6651",
    "linkedin":     "https://www.linkedin.com/in/james-a-smith-217a8941a/",
    "github":       "",
    "portfolio":    "",
    "address":      "1200 Heritage Pkwy",
    "city":         "Mansfield",
    "state":        "TX",
    "state_full":   "Texas",
    "zip":          "76063",
    "country":      "United States",
    "full_address": "1200 Heritage Pkwy, Mansfield, TX 76063",
    "work_authorization":   "US Citizen",
    "requires_sponsorship": "No",
    "expected_salary":      "90000",
    "availability":         "2 weeks",
    "years_experience":     "5",
}

BASE_CV_JAMES = {
    "summary": [
        "AI/ML Engineer with 4+ years of experience building machine learning systems, intelligent APIs, and cloud-native data pipelines at Cloudflare and Nike.",
        "Proficient in Python, PyTorch, TensorFlow, FastAPI, and AWS, with a focus on deploying scalable ML models into production environments.",
        "Experienced designing LLM-powered applications, RAG pipelines, and AI-driven automation workflows using LangChain and vector databases.",
        "Strong background in full-stack development, API integration, and cross-functional collaboration in fast-paced Agile teams.",
    ],
    "experience": [
        {
            "title":    "AI/ML Engineer",
            "company":  "Cloudflare",
            "duration": "Jul 2023 – Present",
            "location": "Remote",
            "bullets": [
                "Designed and deployed ML models into production using PyTorch and TensorFlow, supporting AI-powered product features at scale.",
                "Built LLM-powered APIs and RAG pipelines using LangChain, FAISS, and OpenAI integrations for enterprise automation workflows.",
                "Developed real-time data pipelines processing millions of events daily using Python, Kafka, and AWS Lambda.",
                "Implemented model monitoring, alerting, and observability frameworks supporting model performance and reliability in production.",
                "Collaborated with cross-functional product and engineering teams to translate AI roadmap requirements into deployed solutions.",
            ],
        },
        {
            "title":    "AI/ML Engineer",
            "company":  "Nike",
            "duration": "Jan 2022 – Jun 2023",
            "location": "Remote",
            "bullets": [
                "Built recommendation and classification ML models deployed across Nike's digital platforms serving millions of users.",
                "Developed Python-based ETL pipelines ingesting structured and unstructured data into ML feature stores on AWS.",
                "Integrated third-party AI/ML APIs and fine-tuned transformer models for NLP classification tasks.",
                "Wrote unit and integration tests achieving 90%+ coverage across ML pipeline components.",
            ],
        },
        {
            "title":    "AI Engineer",
            "company":  "Stealth Mode Startup",
            "duration": "Jun 2021 – Dec 2021",
            "location": "Remote",
            "bullets": [
                "Built AI-driven automation tools using Python and early LLM APIs for internal business workflows.",
                "Developed REST APIs with FastAPI to serve ML model predictions to frontend clients.",
                "Collaborated with founders to define AI product roadmap and evaluate emerging ML frameworks.",
            ],
        },
    ],
    "education": {
        "degree":     "Bachelor's Degree – Computer Science",
        "discipline": "Computer Science",
        "university": "The University of Texas at Dallas",
        "graduation": "Sep 2017 – Jun 2021",
        "location":   "Dallas, TX",
    },
    "skills": {
        "Languages":       ["Python", "JavaScript", "TypeScript", "SQL", "Bash"],
        "AI/ML":           ["PyTorch", "TensorFlow", "Scikit-learn", "LangChain", "RAG Pipelines", "Prompt Engineering"],
        "Backend":         ["FastAPI", "Node.js", "REST APIs", "GraphQL", "WebSockets"],
        "Data & Cloud":    ["AWS (Lambda, S3, SageMaker)", "Kafka", "PostgreSQL", "MongoDB", "Redis", "Docker"],
        "LLM & Vector DB": ["OpenAI API", "Azure OpenAI", "FAISS", "Pinecone", "LangChain", "Autogen"],
        "Tools":           ["Git", "GitHub", "Jira", "Postman", "Linux", "Agile / Scrum"],
    },
    "projects": [
        {
            "name":        "RAG Knowledge Assistant",
            "description": "LLM-powered document Q&A system using LangChain, FAISS, and OpenAI GPT-4 serving enterprise internal knowledge bases.",
        },
        {
            "name":        "ML Pipeline Automation",
            "description": "End-to-end ML pipeline orchestrating data ingestion, feature engineering, model training, and deployment on AWS SageMaker.",
        },
    ],
    "certifications": [
        "AWS Certified Machine Learning – Specialty",
        "DeepLearning.AI TensorFlow Developer Certificate",
    ],
}