#include <stdio.h>
#include <stdlib.h>
#include <time.h>

int main(){
    
    //  Manual version
    // int *my_ptr = malloc(3 * sizeof(in

    // my_ptr[0] = 10;
    // my_ptr[1] = 20;
    // my_ptr[2] = 30;

    // setting our seed
    srand(time(NULL));
    
    int size = 5;
    int *my_ptr = malloc(size * sizeof(int));

    for (int i = 0; i < size; i++ ) {
        my_ptr[i] = rand() % 100;
        printf("Number: %d, Location: %p, Value: %d\n", i + 1, &my_ptr[i], my_ptr[i]);
    }

    free(my_ptr);
    my_ptr = NULL;
    
    return 0;
}