#include <stdio.h>
#include <stdlib.h>
#include <time.h>

int main()
{

  int rows = 3;
  int cols = 4;

  // Step 1: Allocate space on the heap for the list (one for list for everything)
  printf("--- Step 1: Allocate space on the heap for the flat list ---\n");
  // int* flat_matrix = (int*)malloc((rows * cols) * sizeof(int));

  // 1. Calculate the size of a single memory address (pointer)
  int pointer_size = sizeof(int);
  // 2. calculate total number of bytes needed for the list
  int list_length = rows * cols;
  // 3. Calculate total number of bytes
  int total_bytes_needed = pointer_size * list_length;
  // 4. Rent that space from the heap as a generic, untyped address
  void *raw_addresses = malloc(total_bytes_needed);
  // 5. Assign the space to a flat array / 1d buffer
  int *flat_matrix = raw_addresses;

  // setting our seed
  srand(time(NULL));

  // step 2: Populating & Printing (Our high performance single loop!)
  printf("\n--- Step 2: Populating and Printing the Flat Grid ---\n");

  // 1. loopthrough the array
  for (int i = 0; i < list_length; i++)
  {
    // 2. assign random values to the arrays index
    flat_matrix[i] = rand() % 100;
    // 3. print the value
    printf("[%2d] ", flat_matrix[i]);
    // 4. check if the values the end of the row
    if ((i + 1) % 4 == 0)
    {
      // 5. print a new line if we are moving onto a new row
      printf("\n");
    }
  }

  // Step 3: Cleaning up the flat array
  printf("\n--- Step 3: Cleaning up our 1D Buffer ---\n");

  // 1. free up the memory
  free(flat_matrix);
  // 2. set the values to null
  flat_matrix = NULL;

  printf("Finished Cleanly!\n");

  return 0;
}