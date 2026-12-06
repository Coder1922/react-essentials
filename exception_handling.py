class NegativeNumberError(Exception):
    pass


def divide_numbers():
    try:
        num1 = int(input("Enter the numerator: "))
        num2 = int(input("Enter the denominator: "))

        if num1 < 0 or num2 < 0:
            raise NegativeNumberError("Negative numbers are not permitted.")

        result = num1 / num2

    except ValueError:
        print("Error: Invalid input. Please enter valid integers.")
    except ZeroDivisionError:
        print("Error: Division by zero is not allowed.")
    except NegativeNumberError as e:
        print(f"Custom Exception: {e}")
    except Exception as e:
        print(f"Unexpected Error: {e}")
    else:
        print(f"Result: {num1} / {num2} = {result:.2f}")
    finally:
        print("Program execution completed.")


if __name__ == "__main__":
    divide_numbers()