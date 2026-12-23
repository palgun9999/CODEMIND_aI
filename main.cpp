#include "student.hpp"
#include "calculator.h"
#include "array_utils.h"

#include <iostream>

int main() {
    Student alice("Alice Sharma", 101);
    int alice_marks[5] = {78, 85, 91, 66, 84};
    alice.set_marks(alice_marks, 5);
    alice.print_report();

    std::cout << "\nQuick math check:\n";
    std::cout << "  10 + 15 = " << add_numbers(10, 15) << "\n";
    std::cout << "  7 / 2   = " << divide_numbers(7, 2) << "\n";

    // Intentional trigger case for divide-by-zero investigation
    int zero_divisor = 0;
    std::cout << "  10 / 0  = " << divide_numbers(10, zero_divisor) << "\n";

    return 0;
}
