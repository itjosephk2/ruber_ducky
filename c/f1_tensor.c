#include <stdio.h>  // For printf so we can print telemetry to the screen
#include <stdlib>   // For malloc and free so we can rent memory
#include <stdarg.h> // For variable arguments (...) so we can create Tensors of any rank!

typedef struct
{
  int rank;    // Number of dimensions (e.g., 1 for vector, 2 for matrix)
  int *shape;  // A pointer (key) to an array holding sizes of each dimension
  int size;    // Total number of elements (calculated by multiplying shape elements)
  float *data; // A pointer (key) to our flat, high-performance contiguous float buffer
} Tensor;