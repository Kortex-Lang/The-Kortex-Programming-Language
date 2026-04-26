# Kortex Loops: Countdown and Randomness
print("Countdown starting...")

x = 5
while x > 0 {
    print(x, "...")
    x = x - 1
}

print("Generating random values:")
# 'repeat' executes the block X times
repeat 3 {
    z = random()
    # We scale the 0-1 value to 0-100
    val = z * 100
    print("Random value: ", val)
}