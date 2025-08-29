from pkg.calculator import Calculator
import sys
calculator = Calculator()
user_input = sys.argv[1]
print(calculator.evaluate(user_input))