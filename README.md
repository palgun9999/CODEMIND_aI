# Sample C/C++ Project (Student Grade Manager)

This small C/C++ project is included so you can immediately test **CodeMind AI** without hunting for a repository.

## Intentional Bugs Included for Testing
1. `src/calculator.c` (`divide_numbers`): No division-by-zero check, and integer division truncates decimals.
2. `src/calculator.c` (`compute_average`): Missing `count <= 0` / `NULL` pointer check, and integer division (`sum / count`) truncates decimals.
3. `src/array_utils.c` (`find_max`): Off-by-one loop `i <= size` reads past the end of `arr`.
4. `src/student.cpp` (`Student::Student`): Unsafe `std::strcpy` into fixed 32-byte `name` buffer.
5. `src/student.cpp` (`Student::set_marks`): Does not clamp `count` to the capacity (`5`) of `marks[5]`.
6. `src/main.cpp` (`main`): Calls `divide_numbers(10, zero_divisor)` with `zero_divisor = 0`.
