# Chapter 1: Foundations of Book-as-Code

## Why Plain Text Endures

As Donald Knuth demonstrated in his work on literate programming and typesetting [@knuth1984], separating structured content from presentation guarantees durability and precision.

## Deterministic Verification

```python test
def calculate_compound(principal: float, rate: float, years: int) -> float:
    return round(principal * ((1 + rate) ** years), 2)

assert calculate_compound(10000, 0.07, 20) == 38696.84
```
