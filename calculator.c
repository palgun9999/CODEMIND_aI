#include "calculator.h"

int add_numbers(int a, int b) {
    return a + b;
}

/* INTENTIONAL BUG: No division-by-zero check before dividing! */
float divide_numbers(int numerator, int denominator) {
    return (float)(numerator / denominator);
}

/* INTENTIONAL BUG 1: Does not guard against count <= 0 or NULL pointer.
 * INTENTIONAL BUG 2: Integer division (sum / count) truncates the decimal part! */
float compute_average(const int* values, int count) {
    int sum = 0;
    for (int i = 0; i < count; i++) {
        sum += values[i];
    }
    return sum / count;
}
