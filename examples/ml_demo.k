# Kortex ML Demo: Matrix-Vector Multiplication
# A simple example of a neural network layer 
# Make sure that you have kortex_math.h in the same folder as the script or installed with kpkg
import "kortex_math.h"

input = [0.5, -1.2, 0.8]
weights = [0.1, 0.2, 0.3, 
           0.4, 0.5, 0.6, 
           0.7, 0.8, 0.9]

# We allocate memory for the result tensor
output = tensor(3)

# We compute: output = input @ weights (3x3 Matrix)
# matmul(a, b, out, rows_a, cols_a, cols_b)
matmul(input, weights, output, 1, 3, 3)

print("Layer output before ReLU:")
print(output)

# Pass each element through the ReLU function
# Note: 'repeat' uses 'i' as the default iterator in C
repeat 3 {
    val = output[i]
    output[i] = relu(val)
}

print("Layer output after ReLU:")
print(output)