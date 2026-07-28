from json_builder import build
import json

def save_posting(job_obj):
    waiting = True
    while(waiting):
        response = input("Would you like to save this posting? (Y/n): ")
        if(response.lower() == "y" or response == ""):
            title = job_obj.get("job_title")
            company = job_obj.get("company_name")

            filename = f"saved_objects/{company} - {title}.json"
            with open(filename, 'w') as file:
                json.dump(job_obj, file)
            
            waiting = False
        elif(response.lower() == "n"):
            waiting = False
        else:
            print("Invalid Choice\n")

def load_posting(filename):
    with open("filename" , "r") as file:
        job_obj = json.load(filename)
    return job_obj

if __name__ == "__main__":
    obj = build()
    if(obj):
        save_posting(obj)