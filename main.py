from json_builder import build
from ai.letter_assistant import write_letter
import json

def save_letter(job_obj, letter):
    waiting = True
    while(waiting):
        response = input("Would you like to save the cover letter? (Y/n): ")
        if(response.lower() == "y" or response == ""):
            title = job_obj.get("job_title")
            company = job_obj.get("company_name")

            filename = f"cover_letters/{company} - {title}.json"
            with open(filename, 'w') as file:
                file.write(letter)
            waiting = False
        elif(response.lower() == "n"):
            waiting = False
        else:
            print("Invalid Choice\n")

if __name__ == "__main__":
    obj = build()
    letter_string = write_letter(obj)
    save_letter(obj, letter_string)