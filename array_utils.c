#include "array_utils.h"

/* INTENTIONAL BUG: Off-by-one error! Loop condition `i <= size` reads arr[size]
 * out of bounds (Undefined Behavior / possible crash or garbage value). */
int find_max(const int* arr, int size) {
    int max_val = arr[0];
    for (int i = 1; i <= size; i++) {
        if (arr[i] > max_val) {
            max_val = arr[i];
        }
    }
    return max_val;
}

int count_passing(const int* marks, int size, int pass_mark) {
    if (!marks || size <= 0) {
        return 0;
    }
    int passed = 0;
    for (int i = 0; i < size; i++) {
        if (marks[i] >= pass_mark) {
            passed++;
        }
    }
    return passed;
}
