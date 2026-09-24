#include <stdio.h>
#include <stdlib.h>

int main()
{
  int rows = 3;
  int cols = 4;

  // Step 1: Allocate space on the heap for 3 pointers (one for each row)
  printf("--- Step 1: Allocate space on the heap for the pointers ---\n");
  // int** matrix = (int**)malloc(rows * sizeof(int*));

  // 1. Calcutate the size of a single memory address (pointer)
  int pointer_size = sizeof(int *); // Evaluate to 8 bytes
  // 2. Calculate total bytes needed for our 3 row-pointers
  int total_bytes_needed = rows * pointer_size; // 3 * 8 = 24 bytes
  // 3. Rent that space from the heap as a generic, untyped address
  void *raw_address = malloc(total_bytes_needed);
  // 4. Tell the compiler to treat this row address as a list of integer pointers
  int **matrix = (int **)raw_address;

  // Step 2: Allocating Columns for each Row
  printf("--- Step 2: Allocating Columns for each Row ---");

  // loop through our 3 rows (0, 1, 2)
  for (int r = 0; r < rows; r++)
  {
    // matrix[r] = (int *)malloc(cols * sizeof(int));

    // 1. Calculate how many bytes we need for 4 integers (columns)
    int row_bytes_needed = cols * sizeof(int); // 4 * 4 = 16 bytes
    // 2. Rent that 16-byte block from the heap
    int *col_array = (int *)malloc(row_bytes_needed);
    // connect this new array address to our master list at slot 'r'
    matrix[r] = col_array;
  }

  // Step 3: populating and printing the Grid
  printf("\n--- Step 3: Populating and Printing the Grid ---\n");

  int counter = 1;
  // nested for loop BigO(n^2) SLOW
  for (int r = 0; r < rows; r++)
  {
    for (int c = 0; c < cols; c++)
    {
      matrix[r][c] = counter++;
      printf("[%2d] ", matrix[r][c]);
    }
    printf("\n");
  }

  // Step 4: Cleaning up our 2D Matrix (The Tree Method)
  printf("\n--- Step 4: Cleaning up our 2D Matrix ---\n");
  for (int r = 0; r < rows; r++)
  {
    // Free the individual row arays (The leaves/ branches)
    free(matrix[r]);
  }
  // Free the master array of pointers (the trunk)
  free(matrix);
  matrix = NULL;

  printf("Finished Cleanly!\n");

  return 0;
}