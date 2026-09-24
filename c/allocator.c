#include <stdio.h> // Kept ONLY for printing our results!

// Our global virtual RAM sandbox! (Make sure this is above your functions)
char raw_ram[1024];

typedef struct
{
  int size;
  int is_free;
} BlockHeader;

void *mem_alloc(int requested_size)
{
  int current_index = 0;

  // We scan through our raw_ram (1024 bytes)
  while (current_index < 1024)
  {
    //  Cast the current position in raw_ram to a BlockHeader pointer
    BlockHeader *header = (BlockHeader *)&raw_ram[current_index];

    //  If the size is 0, this spot has never been used! Lets initialize it.
    if (header->size == 0)
    {
      header->size = requested_size;
      header->is_free = 0; // 0 means occupied (checked in)

      // Return the memory ddress of the data area right AFTER this header
      return (void *)&raw_ram[current_index + sizeof(BlockHeader)];
    }

    // Move to the start of the next block in our virtual RAM
    current_index += sizeof(BlockHeader) + header->size;
  }

  return NULL; // Out of memory!
}

void mem_free(void *payload_ptr)
{
  if (payload_ptr == (void *)0)
    return;

  // 1. Jump 8 bytes backward from the user's data pointer to find the hidden label
  BlockHeader *header = (BlockHeader *)((char *)payload_ptr - sizeof(BlockHeader));

  // 2. Mark the block as a vacant (is_free = 1)
  header->is_free = 1;

  printf("[mem_free]) Successfully freed block of size %d bytes\n", header->size);
}

int main()
{
  printf("--- Step 1:Requesting a location --\n");

  // We ask our custom allocator for a location that can hold 1 integer
  int *my_location = (int *)mem_alloc(sizeof(int));
  printf("Landlord gave us a location address: %p\n", (void *)my_location);

  printf("\n--- Step 2: Tenant writes data to the location ---\n");

  // We write our value (12) directly to that location
  *my_location = 12;
  printf("We stored value %d inside our location!\n", *my_location);

  printf("\n-- Step 3: Returning the location ---\n");

  // We call our custom free to release the location
  mem_free(my_location);
  my_location = ((void *)0); // We clear our key so we don't use it by accident!

  printf("\n--- Step 4: Finished Cleanly! ---\n");

  return 0;
}
