def add(a, b):
    return a + b

def grade(marks, attendance, project_done):
    # 1st new if statement: Input validation
    if marks < 0 or marks > 100 or attendance < 0 or attendance > 100:
        return "Invalid Input"

    if marks >= 90:
        # 2nd new if statement: Check for A+ distinction
        if marks >= 95 and project_done and attendance >= 75:
            return "A+"
        if attendance >= 75:
            return "A"
        else:
            return "B"
    elif marks >= 60:
        if project_done and attendance >= 75:
            return "B"
        elif project_done or attendance >= 75:
            return "C"
        else:
            return "D"
    else:
        for i in range(3):
            if marks + i * 5 >= 60:
                return "C"
        return "F"
