// Online C compiler (editor)
// Write and run C online using this editor.

#include <stdio.h>

int *get_address(int *p_num);
int pointers(int *nums, int size);

int main()
{

  // Excercise 1 Memory
  int age = 25;
  get_address(&age);

  // Excercise 2 Pointers
  int my_nums[4] = {10, 20, 30, 40};

  // 1. Print the actual array name's address inside main()
  printf("\n=== Array Proof ===\n");
  printf("1. In main() - Original array name address:    %p\n", (void *)my_nums);

  // Pass it to the function
  pointers(my_nums, 4);

  return 0;
}

int *get_address(int *p_num)
{

  printf("The value is %d\n", p_num);
  printf("The address is: %p\n", p_num);

  return p_num;
}

int pointers(int *nums, int size)
{

  printf("2. In pointers() - Pointer passed to function: %p\n", (void *)nums);
  printf("3. In pointers() - Address of first element:   %p\n", (void *)&nums[0]);

  return 0;
}