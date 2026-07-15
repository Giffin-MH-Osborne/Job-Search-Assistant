import re

SECTION_KEYWORDS = [
    "overview",
    "responsibilities",
    "duties",
    "tasks",
    "qualifications",
    "skills",
    "benefits",
    "education",
    "experience",
    "company",
    "position",
    "why",
    "specialization",
    "additional",
    "setting",
    "offer"
]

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

def is_section_header(line):
    cleaned = re.sub(r'[^a-z\s]', '', line.lower()).strip()
    words = cleaned.split()

    return any(keyword in words for keyword in SECTION_KEYWORDS) and (len(words) < 3)

def extract_posting_sections(lines):
    sections = {}
    current_section = "general"

    sections[current_section] = []

    for line in lines:
        if(is_section_header(line)):
            cleaned = re.sub(r'[^a-z\s]', '', line.lower()).strip()
            current_section = cleaned
            sections[current_section] = []
        else:
            sections[current_section].append(line)
    return sections



def start():
    lines = process_posting()
    sections = extract_posting_sections(lines)

    for section_name, section_lines in sections.items():
        print(f"===={section_name}====")
        for line in section_lines:
            print(line)
        print()


if __name__ == "__main__":
    start()