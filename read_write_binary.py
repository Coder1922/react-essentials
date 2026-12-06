import pickle


def text_file_operations(filename):
    print("--- Text File Operations ---")
    with open(filename, "w", encoding="utf-8") as file:
        file.write("Department of Computer Science and IT\n")
        file.write("Programme: MCA (2026-2028)\n")

    with open(filename, "a", encoding="utf-8") as file:
        file.write("Experiment 12: File Handling in Python\n")

    with open(filename, "r", encoding="utf-8") as file:
        print(file.read())


def binary_file_operations(filename):
    print("--- Binary File Operations ---")
    student_record = {
        "usn": "26MCA001",
        "name": "Rahul Sharma",
        "specialization": "AI and Machine Learning",
        "marks": [92, 88, 95]
    }

    with open(filename, "wb") as bin_file:
        pickle.dump(student_record, bin_file)

    with open(filename, "rb") as bin_file:
        loaded_record = pickle.load(bin_file)

    for key, value in loaded_record.items():
        print(f"{key.capitalize()}: {value}")


if __name__ == "__main__":
    text_file_operations("sample_text.txt")
    binary_file_operations("student_data.bin")