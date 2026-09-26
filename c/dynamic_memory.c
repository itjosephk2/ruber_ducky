#include <stdio.h>
#include <stdlib.h>

int *get_address(int *p_num);
int pointers(int *nums, int size);

int main()
{

  int *my_ptr = malloc(sizeof(int));
  *my_ptr = 12;

  printf("value stored on the heap: %d\n", *my_ptr);
  printf("Address of heap memory:   %p\n", my_ptr);

  free(my_ptr);
  my_ptr = NULL;

  // printf("Checking the value is now Null: %d\n", *my_ptr);

  return 0;
}