# Kortex Basics: A simple calculator example
print("Welcome to Kortex!")
print("Please enter the first number:")
a = read_number()

print("Please enter the second number:")
b = read_number()

sum_val = a + b
product_val = a * b

print("Sum: ", sum_val)
print("Product: ", product_val)

if sum_val > 100 {
    print("The sum is greater than 100!")
} else {
    print("The sum is less than or equal to 100.")
}