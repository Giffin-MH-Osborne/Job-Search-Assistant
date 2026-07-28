from docx_parser import DocumentParser
from itertools import chain
from sentence_transformers import SentenceTransformer, util
import re
import difflib
import torch
import json

import numpy as np

#The percent the semantics of sections match
MATCH_THRESHOLD = 0.425

#The percentage of (requirements met/total requirements) (as determined by the match threshold above)
JOB_MATCH_THRESHOLD = 0.65

#Indices for the job match tuple
REQUIREMENT = 0
MATCH_PERCENTAGE = 1

PROMPT = """
You are an assistant that writes tailored cover letters using structured inputs.
Follow this exact format:
1. Opening paragraph: express enthusiasm and reference the role + company.
2. Match paragraph: highlight the top 3–5 strongest matches from the matched requirements.
3. Experience paragraph: include one concrete example from the user's background that aligns with the job.
4. Closing paragraph: confident, concise, and forward-looking.

Do not invent experience. Only use provided data.
Mirror the language of the job description.
Keep tone professional but warm.
"""

CANONICAL_SECTIONS = {
    "summary": [
        "summary",
        "job summary",
        "role summary",
        "position summary",
        "overview",
        "job overview",
        "the opportunity",
        "description",
        "job description",
        "position description",
        "about the role",
        "role overview"
    ],

    "responsibilities": [
        "responsibilities",
        "key responsibilities",
        "primary responsibilities",
        "duties",
        "key duties",
        "tasks",
        "what you'll do",
        "what you will do",
        "role responsibilities",
        "day to day",
        "your role",
        "job duties",
        "core duties"
    ],

    "skills": [
        "skills",
        "required skills",
        "technical skills",
        "soft skills",
        "skills required",
        "skills and abilities",
        "competencies",
        "technical competencies",
        "core competencies",
        "nice to haves",
        "nice-to-have skills",
        "preferred skills",
        "programming languages",
        "frameworks",
        "databases",
        "cloud and infrastructure",
        "scripting",
        "machine learning",
        "requirements",
        "technical requirements",
        "what you bring",
        "candidate must",
        "must possess",
        "must have"
    ],

    "experience": [
        "experience",
        "work experience",
        "professional experience",
        "relevant experience",
        "previous experience",
        "past experience",
        "background",
        "required experience",
        "preferred experience",
        "minimum experience",
        "years of experience",
        "experience required",
        "experience needed",
        "experience with",
        "qualifications",
        "required qualifications",
        "preferred qualifications",
        "minimum qualifications",
        "professional background"
    ],

    "education": [
        "education",
        "educational requirements",
        "academic requirements",
        "degree",
        "degrees",
        "bachelor",
        "master",
        "phd",
        "diploma",
        "certification",
        "certifications",
        "academic background",
        "training",
        "coursework"
    ],

    "company_info": [
        "about our company",
        "company overview",
        "who we are",
        "about us",
        "about the company",
        "company background",
        "mission",
        "vision",
        "values"
    ],

    "benefits": [
        "benefits",
        "what we offer",
        "perks",
        "compensation and benefits",
        "why join us",
        "why work with us",
        "employee benefits"
    ],

    "application_process": [
        "application process",
        "how to apply",
        "application questions",
        "next steps",
        "hiring process"
    ]
}

model = SentenceTransformer("sentence-transformers/multi-qa-mpnet-base-dot-v1")

def clean_input(lines):
    while("" in lines):
        lines.remove("")
    return lines

def process_posting():
    prompt = "Paste the job posting below (Type END when finished):"
    print(prompt)
    lines = []
    end_of_file = False
    while(not end_of_file):
        line = input(">")
        if(line.strip() == "END"):
            end_of_file = True
        else:
            lines.append(line)
    
    lines = clean_input(lines)

    return lines

def classify_semantics(header):
    best_score = 0
    best_category = "other"
    for category, phrases in CANONICAL_SECTIONS.items():
        # print(f"Category: {category}")
        i = 0
        for phrase in phrases:
            score = difflib.SequenceMatcher(None, header, phrase).ratio()
            # print(f"Iteration {i}: Score: {score} Best Score: {best_score} Best Category: {best_category}")
            if score > best_score:
                best_score = score
                best_category = category
            i += 1

    return best_category

def classify_section(line):
    #lowercase and remove punctuation
    cleaned = re.sub(r'[^a-z\s]', '', line.lower()).strip()
    words = cleaned.split(" ")

    if(line.endswith(":")):
        return classify_semantics(cleaned)

    if(len(words) < 4 and (line.istitle() or line.isupper())):
        return classify_semantics(cleaned)
    
    return None

def extract_key_value(line):
    match = re.match('^\\s*(.+?)\\s*:\\s*(.+)$', line.lower())
    if(match):
        key = match.group(1).strip()
        value = match.group(2).strip()

        key = classify_semantics(key)

        return key, value
    return None, None

def is_skills_line(line):
    skill_keywords = [
        "java", "python", "spring", "docker", "kafka", "sql", "git",
        "experience", "knowledge", "proficiency", "familiarity",
        "framework", "technology", "tools", "languages",
        "machine learning", "ml", "deep learning",
        "neural", "nlp", "computer vision", "automation",
        "model", "training", "deployment",
        "mlo ps", "pipeline", "feature engineering"
    ]

    # If the line contains legal boilerplate keywords, reject it
    boilerplate_keywords = [
    "equal opportunity", "disability", "accommodation",
    "policy", "rights", "poster", "accessibility",
    "vacancy", "hiring process", "compliance", "regulations",
    "eeo", "know your rights", "privacy", "legal", "business interests"
]

    skills = any(k in line.lower() for k in skill_keywords)
    boilerplate = any(k in line.lower() for k in boilerplate_keywords)

    return ((skills and len(line.split()) < 20) and not boilerplate)

def extract_sections(lines):
    sections = {}
    current_section = "general"

    sections[current_section] = []

    for line in lines:
        category = classify_section(line)
        if(category):
            current_section = category
            if(not sections.get(category)):
                sections[current_section] = []
        elif((":" in line) and not(("required" in line) or ("preferred" in line))):
            key, value = extract_key_value(line)
            values = value.split(',')
            if(sections.get(key)):
                sections[key].extend(values)
            else:
                sections[key] = values
        else:
            if(current_section == "skills"):
               if(is_skills_line(line)):
                sections[current_section].append(line)
            else:
                sections[current_section].append(line)

    return sections

def parse_resume():
    file = "docs/resume.docx"
    doc = DocumentParser(file)
    lines = []
    for _type, item in doc.parse():
        if(type(item) == dict):
            lines.append(item['text'])
    sections = extract_sections(lines)
    return sections

def transform_sentences(section):
    embeddings = model.encode(section)
    return embeddings

def compare_sections(category, job_details, resume_details):
    #Grab the dedicated sections of resume/job posting
    job_expectations = job_details[category]
    resume_capabilities = resume_details[category]

    #vectorize each section
    job_embeddings = transform_sentences(job_expectations)
    resume_embeddings = transform_sentences(resume_capabilities)

    #
    similarity_scores = util.cos_sim(job_embeddings, resume_embeddings)

    similarities = torch.argmax(similarity_scores, dim=1)

    met_expectations_score = []

    for i in range(len(similarities)):
        met_expectations_score.append(similarity_scores[i][similarities[i]])
    return met_expectations_score

def get_sections(job_details, resume_details): 
    matching = []
    total_comparisons = 0

    #Job Skills <--> Resume Skills
    if(job_details.get("skills") and resume_details.get("skills")):
        print("Checking Skills....")
        skill_fit = compare_sections("skills", job_details, resume_details)
        for i in range(len(skill_fit)):
            total_comparisons += 1
            fit = skill_fit[i]
            if(fit > MATCH_THRESHOLD):
                matching.append((job_details.get("skills")[i], fit))

    if(job_details.get("experience") and resume_details.get("experience")):
        print("Checking Experience....")
        experience_fit = compare_sections("experience", job_details, resume_details)
        for i in range(len(experience_fit)):
            total_comparisons += 1
            fit = experience_fit[i]
            if(fit > MATCH_THRESHOLD):
                matching.append((job_details.get("experience")[i], fit))
    try:
        overall_match = len(matching) / total_comparisons
    except(ZeroDivisionError):
        overall_match = 0
        print("No Sections Found")
    # for pair in matching:
    #     print(f"Requirement: {pair[0]}\n Score: {pair[1]}\n")

    if(overall_match > JOB_MATCH_THRESHOLD):
        return matching
    return None 

def jsonify(matches, resume_sections, description):
    job_title = input("Input the Job Title: ")
    company = input("Input the Company Name: ")
    top_matches = []
    medium_matches = []
    match_scores = {}

    for match in matches:
        if(match[MATCH_PERCENTAGE] > 70):
            top_matches.append(match[REQUIREMENT])
        else:
            medium_matches.append(match[REQUIREMENT])
        match_scores[match[REQUIREMENT]] = match[MATCH_PERCENTAGE]
    skills = resume_sections.get("skills")
    education = resume_sections.get("education")
    experience = resume_sections.get("experience")

    job_obj = {
        "job_title": job_title,
        "company_name": company,
        "summary": description,
        "top_matches": top_matches,
        "medium_matches": medium_matches,
        "hiree_skills": skills,
        "hiree_education": education,
        "hiree_experience": experience
    }

    return job_obj

def build():
    lines = process_posting()
    job_sections = extract_sections(lines)
    resume_sections = parse_resume()
    matches = get_sections(job_sections, resume_sections)
    if(matches):
        job_obj = jsonify(matches, resume_sections, job_sections.get("summary"))
        return job_obj
    return None

if __name__ == "__main__":
    build()