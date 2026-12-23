#ifndef CALCULATOR_H
#define CALCULATOR_H

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Adds two integers and returns the result.
 */
int add_numbers(int a, int b);

/**
 * Divides numerator by denominator.
 */
float divide_numbers(int numerator, int denominator);

/**
 * Computes the average of an integer array.
 */
float compute_average(const int* values, int count);

#ifdef __cplusplus
}
#endif

#endif /* CALCULATOR_H */
