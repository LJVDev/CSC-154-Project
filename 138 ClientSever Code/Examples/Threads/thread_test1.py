# Program to ikkustrate threading 

import threading


def print_cube(num):
	print("Cube: {}" .format(num * num * num))

def print_square(num):
	print("Square: {}" .format(num * num))

if __name__== "__main__":
	side_s = int(input("Get length of the side of a square:"))
	side_c = int(input("Get length of the side of a cube:"))
	t1 = threading.Thread(target=print_square, args=(side_s,))
	t2 = threading.Thread(target=print_cube, args=(side_c,)) 

	t1.start()
	t2.start()

	t1.join()
	t2.join()

	print("Done!")

