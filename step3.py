import lizard

result = lizard.analyze_file("sample.py")

print("File:", result.filename)
print("Total lines of code:", result.nloc)
print()

for func in result.function_list:
    print(f"Function: {func.name}")
    print(f"  Complexity (CCN): {func.cyclomatic_complexity}")
    print(f"  Lines of code:    {func.nloc}")
    print(f"  Parameters:       {func.parameter_count}")
    print()
    