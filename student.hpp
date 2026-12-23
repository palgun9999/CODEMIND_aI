#ifndef STUDENT_HPP
#define STUDENT_HPP

#include <string>

class Student {
private:
    char name[32];
    int roll_number;
    int marks[5];
    int marks_count;

public:
    Student(const char* student_name, int roll);
    void set_marks(const int* scores, int count);
    float get_average() const;
    int get_highest_mark() const;
    void print_report() const;
};

#endif // STUDENT_HPP
