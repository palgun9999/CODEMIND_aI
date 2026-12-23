#include "student.hpp"
#include "array_utils.h"
#include "calculator.h"

#include <cstring>
#include <iostream>

/* INTENTIONAL BUG: Uses unsafe strcpy into fixed 32-byte buffer without length check. */
Student::Student(const char* student_name, int roll) : roll_number(roll), marks_count(0) {
    std::strcpy(name, student_name);
    for (int i = 0; i < 5; i++) {
        marks[i] = 0;
    }
}

void Student::set_marks(const int* scores, int count) {
    if (!scores || count <= 0) {
        return;
    }
    /* INTENTIONAL BUG: Does not clamp count to the array capacity of 5! */
    marks_count = count;
    for (int i = 0; i < count; i++) {
        marks[i] = scores[i];
    }
}

float Student::get_average() const {
    return compute_average(marks, marks_count);
}

int Student::get_highest_mark() const {
    return find_max(marks, marks_count);
}

void Student::print_report() const {
    std::cout << "Student: " << name << " (Roll #" << roll_number << ")\n";
    std::cout << "  Average Score : " << get_average() << "\n";
    std::cout << "  Highest Mark  : " << get_highest_mark() << "\n";
    std::cout << "  Subjects Pass : " << count_passing(marks, marks_count, 40)
              << "/" << marks_count << "\n";
}
