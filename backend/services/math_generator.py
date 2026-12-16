"""Procedural on-the-fly math question generator for Class 6–10 topics."""
from __future__ import annotations
from fractions import Fraction
import math
import random
import re
from typing import Callable, Dict, List, Optional


def _norm_text(text: str) -> str:
    cleaned = re.sub(r"[^\w\s]", "", text.lower())
    return " ".join(cleaned.split())


def _fmt_frac(f: Fraction) -> str:
    if f.denominator == 1:
        return str(f.numerator)
    return f"{f.numerator}/{f.denominator}"


def _build_mcq(
    text: str,
    correct,
    candidate_distractors: list,
    difficulty: str,
    explanation: str,
    fallback_gen: Optional[Callable[[int], str]] = None,
) -> dict:
    """Construct a validated 4-option MCQ dict with unique options and randomized answer index."""
    correct_str = str(correct).strip()
    seen = {correct_str}
    distractors: List[str] = []

    for d in candidate_distractors:
        ds = str(d).strip()
        if ds and ds not in seen:
            seen.add(ds)
            distractors.append(ds)
        if len(distractors) == 3:
            break

    step = 1
    while len(distractors) < 3:
        if fallback_gen:
            cand = str(fallback_gen(step)).strip()
        elif correct_str.lstrip("-").isdigit():
            val = int(correct_str)
            cand = str(val + (step if step % 2 == 1 else -step))
        else:
            cand = f"{correct_str} ({step})"
        if cand not in seen:
            seen.add(cand)
            distractors.append(cand)
        step += 1

    idx = random.randint(0, 3)
    options = list(distractors)
    options.insert(idx, correct_str)

    return {
        "text": text.strip(),
        "options": options,
        "correct_option_index": idx,
        "correct_answer": correct_str,
        "difficulty": difficulty,
        "explanation": explanation.strip(),
        "question_type": "MCQ",
    }


def _num_distractors(val: int, offsets=(-2, -1, 1, 2, 3, -3, 4, 5, 10, -10)) -> List[str]:
    picks = [val + off for off in offsets if val + off >= 0 or val < 0]
    random.shuffle(picks)
    return [str(p) for p in picks[:6]]


# =====================================================================
# 1. SQUARES AND CUBES
# =====================================================================
def _sq_easy():
    t = random.choice([0, 1, 2, 3])
    if t == 0:
        n = random.randint(11, 35)
        ans = n * n
        return _build_mcq(
            f"What is the square of {n}?",
            ans, [ans - n, ans + n, ans + 10, n * 2], "Easy",
            f"{n}² = {n} × {n} = {ans}."
        )
    if t == 1:
        r = random.randint(11, 30)
        sq = r * r
        return _build_mcq(
            f"What is the square root of {sq}?",
            r, [r - 1, r + 1, r + 2, r - 2], "Easy",
            f"Since {r} × {r} = {sq}, √{sq} = {r}."
        )
    if t == 2:
        n = random.randint(4, 15)
        ans = n ** 3
        return _build_mcq(
            f"What is the cube of {n}?",
            ans, [n * n, ans - n, ans + n, n * 3], "Easy",
            f"{n}³ = {n} × {n} × {n} = {ans}."
        )
    n = random.randint(5, 25)
    return _build_mcq(
        f"How many natural numbers lie between {n}² and {n + 1}²?",
        2 * n, [2 * n + 1, 2 * n - 1, n, n + 1], "Easy",
        f"Between n² and (n + 1)², there are 2n non-square numbers. Here 2 × {n} = {2 * n}."
    )


def _sq_medium():
    t = random.choice([0, 1, 2, 3])
    if t == 0:
        r = random.randint(4, 15)
        cube = r ** 3
        return _build_mcq(
            f"What is the cube root of {cube}?",
            r, [r - 1, r + 1, r + 2, r * 2], "Medium",
            f"Since {r} × {r} × {r} = {cube}, ∛{cube} = {r}."
        )
    if t == 1:
        n = random.randint(12, 45)
        ans = 2 * n + 1
        return _build_mcq(
            f"Evaluate without direct squaring: {n + 1}² - {n}²",
            ans, [1, 2 * n, 2 * n + 2, n + 1], "Medium",
            f"Using (n + 1)² - n² = 2n + 1: ({n + 1})² - {n}² = {n + 1} + {n} = {ans}."
        )
    if t == 2:
        p = random.choice([2, 3, 5, 7])
        q = random.choice([2, 3, 5, 7])
        num = (q * q) * p
        return _build_mcq(
            f"By what smallest natural number must {num} be multiplied to make it a perfect square?",
            p, [q, p * q, p + 1, p * 2], "Medium",
            f"{num} = {q}² × {p}. Multiplying by {p} pairs all prime factors to give {q * p}²."
        )
    k = random.randint(5, 18)
    return _build_mcq(
        f"What is the sum of the first {k} odd natural numbers?",
        k * k, [k * (k + 1), k * 2, (k - 1) ** 2, (k + 1) ** 2], "Medium",
        f"The sum of the first n odd natural numbers is n². For n = {k}, {k}² = {k * k}."
    )


def _sq_hard():
    t = random.choice([0, 1, 2])
    if t == 0:
        r = random.randint(15, 45)
        extra = random.randint(5, r - 2)
        num = r * r + extra
        return _build_mcq(
            f"What is the least natural number that must be subtracted from {num} to make it a perfect square?",
            extra, [extra + 2, extra - 1, (r + 1) ** 2 - num, r], "Hard",
            f"{r}² = {r * r} and {r + 1}² = {(r + 1) ** 2}. Subtracting {num} - {r * r} = {extra} gives {r * r}."
        )
    if t == 1:
        r = random.randint(15, 42)
        gap = random.randint(4, r)
        num = (r + 1) ** 2 - gap
        return _build_mcq(
            f"What is the least natural number that must be added to {num} to make it a perfect square?",
            gap, [num - r * r, gap + 2, gap - 1, r + 1], "Hard",
            f"{r}² = {r * r} and {r + 1}² = {(r + 1) ** 2}. Adding {(r + 1) ** 2} - {num} = {gap} makes {(r + 1) ** 2}."
        )
    m = random.randint(3, 12)
    a, b, c = 2 * m, m * m - 1, m * m + 1
    return _build_mcq(
        f"Find the Pythagorean triplet whose smallest even member is {a}.",
        f"({a}, {b}, {c})",
        [f"({a}, {b - 2}, {c})", f"({a}, {b}, {c + 2})", f"({a}, {a + 2}, {a + 4})"],
        "Hard",
        f"Set 2m = {a} ⇒ m = {m}. Triplet is (2m, m² - 1, m² + 1) = ({a}, {b}, {c})."
    )


# =====================================================================
# 2. EXPONENTS
# =====================================================================
def _exp_easy():
    t = random.choice([0, 1, 2])
    if t == 0:
        base = random.randint(2, 9)
        m, n = random.randint(2, 6), random.randint(2, 6)
        return _build_mcq(
            f"Simplify: {base}^{m} × {base}^{n}",
            f"{base}^{m + n}",
            [f"{base}^{m * n}", f"{base}^{abs(m - n) + 1}", f"{base * 2}^{m + n}"],
            "Easy",
            f"Using aᵐ × aⁿ = aᵐ⁺ⁿ: {base}^{m} × {base}^{n} = {base}^{m + n}."
        )
    if t == 1:
        base = random.randint(2, 7)
        exp = random.choice([2, 3])
        return _build_mcq(
            f"What is the value of {base}⁻{exp}?",
            f"1/{base ** exp}",
            [f"-{base ** exp}", f"{base ** exp}", f"1/{base * exp}"],
            "Easy",
            f"Using a⁻ⁿ = 1/aⁿ: {base}⁻{exp} = 1/{base ** exp}."
        )
    num = random.randint(11, 99)
    z = random.randint(2, 5)
    dec_str = "0." + ("0" * (z - 1)) + str(num)
    mant = f"{num / 10:.1f}"
    return _build_mcq(
        f"Express {dec_str} in standard form (scientific notation).",
        f"{mant} × 10⁻{z}",
        [f"{mant} × 10⁻{z + 1}", f"{mant} × 10⁻{max(1, z - 1)}", f"{mant} × 10^{z}"],
        "Easy",
        f"Shifting the decimal {z} places to the right gives {mant} × 10⁻{z}."
    )


def _exp_medium():
    t = random.choice([0, 1, 2])
    if t == 0:
        base = random.choice([2, 3, 5])
        x_val = random.randint(2, 6)
        shift = random.randint(1, 3)
        rhs = base ** (x_val + shift)
        return _build_mcq(
            f"Find x if {base}^(x + {shift}) = {rhs}.",
            x_val, _num_distractors(x_val), "Medium",
            f"{rhs} = {base}^{x_val + shift}. Equating exponents: x + {shift} = {x_val + shift} ⇒ x = {x_val}."
        )
    if t == 1:
        a = random.randint(2, 5)
        b = random.randint(2, 5)
        if a == b:
            b += 1
        ans = a * a + b * b
        return _build_mcq(
            f"Evaluate: (1/{a})⁻² + (1/{b})⁻²",
            ans, _num_distractors(ans, (-4, -2, 2, 4, 6)), "Medium",
            f"(1/{a})⁻² + (1/{b})⁻² = {a}² + {b}² = {a*a} + {b*b} = {ans}."
        )
    base = random.randint(2, 9)
    p = random.randint(3, 6)
    q = random.randint(2, 4)
    return _build_mcq(
        f"Simplify: ({base}^{p})^{q}",
        f"{base}^{p * q}",
        [f"{base}^{p + q}", f"{base}^{p + q + 1}", f"{base * q}^{p}"],
        "Medium",
        f"Using (aᵐ)ⁿ = aᵐⁿ: ({base}^{p})^{q} = {base}^({p}×{q}) = {base}^{p * q}."
    )


def _exp_hard():
    t = random.choice([0, 1])
    if t == 0:
        base = random.choice([2, 3, 5])
        x_val = random.randint(-3, 3)
        if x_val == 0:
            x_val = 2
        c = random.choice([1, -1])
        exp = 2 * x_val + c
        rhs_str = str(base ** exp) if exp >= 0 else f"1/{base ** (-exp)}"
        sign_str = f"+ {c}" if c > 0 else f"- {abs(c)}"
        return _build_mcq(
            f"Solve for x: {base}^(2x {sign_str}) = {rhs_str}",
            x_val, [x_val + 1, x_val - 1, -x_val if x_val != 0 else 4, x_val + 2], "Hard",
            f"{rhs_str} = {base}^{exp}. Equating exponents: 2x {sign_str} = {exp} ⇒ x = {x_val}."
        )
    p = random.choice([2, 3, 5])
    q = random.choice([3, 4, 7])
    if p == q:
        q += 2
    x_val = random.randint(2, 5)
    a_exp = x_val - 1
    b_exp = x_val + 1
    # (p/q)^(x-a) = (q/p)^(x-b) -> x-a = b-x -> 2x = a+b
    s = 2 * x_val
    a1 = random.randint(1, s - 1)
    b1 = s - a1
    return _build_mcq(
        f"If ({p}/{q})^(x - {a1}) = ({q}/{p})^(x - {b1}), find x.",
        x_val, _num_distractors(x_val), "Hard",
        f"({q}/{p})^(x - {b1}) = ({p}/{q})^({b1} - x). So x - {a1} = {b1} - x ⇒ 2x = {a1 + b1} ⇒ x = {x_val}."
    )


# =====================================================================
# 3. NUMBER SYSTEM / RATIONAL NUMBERS
# =====================================================================
def _numsys_easy():
    t = random.choice([0, 1])
    if t == 0:
        a = random.randint(2, 9)
        b = random.randint(a + 1, 13)
        while math.gcd(a, b) != 1:
            b += 1
        return _build_mcq(
            f"What is the multiplicative inverse (reciprocal) of -{a}/{b}?",
            f"-{b}/{a}", [f"{b}/{a}", f"{a}/{b}", f"-{a}/{b}"], "Easy",
            f"The reciprocal of a/b keeps the same sign: (-{a}/{b}) × (-{b}/{a}) = 1."
        )
    a = random.randint(2, 9)
    b = random.randint(3, 11)
    return _build_mcq(
        f"What is the additive inverse of -{a}/{b}?",
        _fmt_frac(Fraction(a, b)),
        [f"-{_fmt_frac(Fraction(a, b))}", _fmt_frac(Fraction(b, a)), "0"],
        "Easy",
        f"Additive inverse flips the sign so their sum is 0: (-{_fmt_frac(Fraction(a, b))}) + {_fmt_frac(Fraction(a, b))} = 0."
    )


def _numsys_medium():
    t = random.choice([0, 1, 2])
    if t == 0:
        d1 = random.choice([3, 4, 5, 6, 8])
        d2 = random.choice([3, 4, 5, 6, 8])
        f1 = Fraction(random.randint(1, d1 - 1), d1)
        f2 = Fraction(random.randint(1, d2 - 1), d2)
        ans = f1 - f2
        return _build_mcq(
            f"What rational number should be added to {_fmt_frac(f2)} to get {_fmt_frac(f1)}?",
            _fmt_frac(ans),
            [_fmt_frac(f1 + f2), _fmt_frac(f2 - f1), _fmt_frac(ans + Fraction(1, 2))],
            "Medium",
            f"Required number = {_fmt_frac(f1)} - {_fmt_frac(f2)} = {_fmt_frac(ans)}."
        )
    if t == 1:
        n = random.randint(10, 45)
        return _build_mcq(
            f"Convert the decimal number {n} into binary (base 2).",
            bin(n)[2:],
            [bin(n + 1)[2:], bin(n - 1)[2:], bin(n + 2)[2:]],
            "Medium",
            f"{n} in binary (base 2) is ({bin(n)[2:]})₂."
        )
    d = random.choice([1, 2, 4, 5, 7, 8])
    ans = Fraction(d, 9)
    return _build_mcq(
        f"Express the recurring decimal 0.{d}{d}{d}... in lowest form p/q.",
        _fmt_frac(ans),
        [f"{d}/10", f"{d}/11", f"{d}/99"],
        "Medium",
        f"Let x = 0.{d}{d}{d}... ⇒ 10x - x = {d} ⇒ 9x = {d} ⇒ x = {_fmt_frac(ans)}."
    )


def _numsys_hard():
    t = random.choice([0, 1])
    if t == 0:
        f1 = Fraction(random.randint(2, 7), random.choice([3, 4, 5, 6]))
        f2 = Fraction(random.randint(1, 5), random.choice([4, 5, 6]))
        if f1 == f2:
            f1 += Fraction(1, 2)
        ans = (f1 + f2) / (f1 - f2)
        return _build_mcq(
            f"Divide the sum of {_fmt_frac(f1)} and {_fmt_frac(f2)} by their difference ({_fmt_frac(f1)} - {_fmt_frac(f2)}).",
            _fmt_frac(ans),
            [_fmt_frac(1 / ans), _fmt_frac(f1 + f2), _fmt_frac(ans + 1)],
            "Hard",
            f"Sum = {_fmt_frac(f1 + f2)}, Difference = {_fmt_frac(f1 - f2)}. Quotient = {_fmt_frac(ans)}."
        )
    d1 = random.randint(1, 8)
    d2 = random.randint(0, 8)
    if d1 == d2:
        d2 = (d2 + 1) % 9
    # 0.d1 d2bar = (10*d1 + d2 - d1)/90
    val = Fraction(9 * d1 + d2, 90)
    return _build_mcq(
        f"If p/q (in lowest terms) equals 0.{d1}{d2}{d2}{d2}..., find p + q.",
        val.numerator + val.denominator,
        _num_distractors(val.numerator + val.denominator, (-3, -1, 1, 2, 5)),
        "Hard",
        f"0.{d1}{d2}... = ({10*d1 + d2} - {d1})/90 = {9*d1 + d2}/90 = {_fmt_frac(val)}. So p + q = {val.numerator + val.denominator}."
    )


# =====================================================================
# 4. QUADRILATERALS
# =====================================================================
def _quad_easy():
    a = random.randint(55, 105)
    b = random.randint(60, 110)
    c = random.randint(50, 100)
    d = 360 - (a + b + c)
    return _build_mcq(
        f"Three angles of a quadrilateral measure {a}°, {b}°, and {c}°. Find the fourth angle.",
        f"{d}°", [f"{d + 10}°", f"{max(10, d - 10)}°", f"{180 - a}°"], "Easy",
        f"Sum of angles = 360°. Fourth angle = 360° - ({a}° + {b}° + {c}°) = {d}°."
    )


def _quad_medium():
    t = random.choice([0, 1, 2])
    if t == 0:
        n = random.choice([5, 6, 8, 9, 10, 12])
        ext = 360 // n
        return _build_mcq(
            f"Each exterior angle of a regular polygon is {ext}°. How many sides does the polygon have?",
            n, _num_distractors(n, (-2, -1, 1, 2, 3)), "Medium",
            f"Number of sides = 360° ÷ {ext}° = {n}."
        )
    if t == 1:
        k1, k2 = random.choice([(1, 2), (2, 3), (4, 5), (3, 7)])
        unit = 180 // (k1 + k2)
        ans = k1 * unit
        return _build_mcq(
            f"Two adjacent angles of a parallelogram are in the ratio {k1} : {k2}. Find the smaller angle.",
            f"{ans}°", [f"{k2 * unit}°", f"{ans + 12}°", f"{max(10, ans - 10)}°"], "Medium",
            f"Adjacent angles sum to 180°: ({k1} + {k2})x = 180° ⇒ x = {unit}°. Smaller angle = {k1} × {unit}° = {ans}°."
        )
    n = random.randint(5, 11)
    diags = n * (n - 3) // 2
    return _build_mcq(
        f"How many diagonals does a convex {n}-sided polygon have?",
        diags, _num_distractors(diags, (-3, -2, 2, 3, 5)), "Medium",
        f"Diagonals = n(n - 3)/2 = {n}({n - 3})/2 = {diags}."
    )


def _quad_hard():
    t = random.choice([0, 1])
    if t == 0:
        scale = random.randint(1, 5)
        d1, d2, side = 6 * scale, 8 * scale, 5 * scale
        perim = 4 * side
        return _build_mcq(
            f"The diagonals of a rhombus measure {d1} cm and {d2} cm. Find the perimeter of the rhombus.",
            f"{perim} cm", [f"{side} cm", f"{2 * (d1 + d2)} cm", f"{perim + 8} cm"], "Hard",
            f"Half-diagonals are {d1//2} cm and {d2//2} cm. Side = √({d1//2}² + {d2//2}²) = {side} cm. Perimeter = 4 × {side} = {perim} cm."
        )
    n = random.choice([8, 9, 10, 12, 15, 18])
    interior = (n - 2) * 180 // n
    return _build_mcq(
        f"If each interior angle of a regular polygon measures {interior}°, how many sides does it have?",
        n, _num_distractors(n, (-2, -1, 1, 2, 4)), "Hard",
        f"Exterior angle = 180° - {interior}° = {180 - interior}°. Sides = 360° ÷ {180 - interior}° = {n}."
    )


# =====================================================================
# 5. PLAYING WITH NUMBER
# =====================================================================
def _pwn_easy():
    a = random.randint(2, 8)
    b = random.randint(1, 9)
    if a == b:
        b = (b % 9) + 1
    num1 = 10 * a + b
    num2 = 10 * b + a
    return _build_mcq(
        f"What is the quotient when ({num1} + {num2}) is divided by 11?",
        a + b, _num_distractors(a + b), "Easy",
        f"{num1} + {num2} = 11 × ({a} + {b}) = {11 * (a + b)}, so dividing by 11 gives {a + b}."
    )


def _pwn_medium():
    t = random.choice([0, 1])
    if t == 0:
        a = random.randint(1, 8)
        b = random.randint(1, 8)
        x = (9 - ((a + b) % 9)) % 9
        return _build_mcq(
            f"If the 3-digit number {a}{b}x (where x is the units digit) is divisible by 9, find a valid digit x.",
            x, [d for d in range(10) if (a + b + d) % 9 != 0][:4], "Medium",
            f"Sum of digits = {a} + {b} + x = {a + b} + x. Choosing x = {x} makes {a + b + x}, which is divisible by 9."
        )
    a = random.randint(4, 9)
    b = random.randint(1, a - 1)
    diff = 9 * (a - b)
    return _build_mcq(
        f"A 2-digit number ab exceeds its reversed number ba by {diff}. What is (a - b)?",
        a - b, _num_distractors(a - b), "Medium",
        f"(10a + b) - (10b + a) = 9(a - b) = {diff} ⇒ a - b = {diff} ÷ 9 = {a - b}."
    )


def _pwn_hard():
    t = random.choice([0, 1])
    if t == 0:
        a = random.randint(4, 9)
        c = random.randint(1, a - 1)
        diff = 99 * (a - c)
        return _build_mcq(
            f"For a 3-digit number abc (with a > c), abc - cba = {diff}. Find the value of (a - c).",
            a - c, _num_distractors(a - c), "Hard",
            f"abc - cba = 99(a - c) = {diff} ⇒ a - c = {diff} ÷ 99 = {a - c}."
        )
    # 5-digit divisibility by 11: d1 d2 d3 x d5
    d1, d2, d3, d5 = random.randint(2, 8), random.randint(1, 7), random.randint(2, 8), random.randint(1, 8)
    odd_sum = d1 + d3 + d5
    # odd_sum - (d2 + x) ≡ 0 (mod 11)
    valid_x = next((x for x in range(10) if (odd_sum - (d2 + x)) % 11 == 0), None)
    if valid_x is None:
        d1, d2, d3, d5, valid_x = 9, 4, 8, 2, 4
    return _build_mcq(
        f"If the 5-digit number {d1}{d2}{d3}x{d5} is divisible by 11, find the digit x.",
        valid_x, [d for d in range(10) if d != valid_x][:4], "Hard",
        f"Odd places = {d1}+{d3}+{d5} = {d1+d3+d5}; Even places = {d2}+x. For divisibility by 11, x = {valid_x}."
    )


# =====================================================================
# 6. EXPANSIONS
# =====================================================================
def _expn_easy():
    a = random.randint(2, 9)
    b = random.randint(2, 9)
    return _build_mcq(
        f"What is the coefficient of xy in the expansion of ({a}x - {b}y)²?",
        -2 * a * b, [2 * a * b, -a * b, a * b, -2 * (a + b)], "Easy",
        f"({a}x - {b}y)² = {a*a}x² - 2({a})({b})xy + {b*b}y². Coefficient of xy is {-2 * a * b}."
    )


def _expn_medium():
    t = random.choice([0, 1, 2])
    if t == 0:
        k = random.randint(3, 12)
        ans = k * k - 2
        return _build_mcq(
            f"If x + 1/x = {k}, find the value of x² + 1/x².",
            ans, [k * k, k * k + 2, 2 * k, ans - 2], "Medium",
            f"Squaring both sides: x² + 2 + 1/x² = {k * k} ⇒ x² + 1/x² = {k * k} - 2 = {ans}."
        )
    if t == 1:
        k = random.randint(3, 11)
        ans = k * k + 2
        return _build_mcq(
            f"If x - 1/x = {k}, find the value of x² + 1/x².",
            ans, [k * k - 2, k * k, 2 * k, ans + 2], "Medium",
            f"Squaring both sides: x² - 2 + 1/x² = {k * k} ⇒ x² + 1/x² = {k * k} + 2 = {ans}."
        )
    d = random.randint(2, 9)
    a, b = 100 + d, 100 - d
    ans = a * b
    return _build_mcq(
        f"Evaluate {a} × {b} using the identity (x + y)(x - y) = x² - y².",
        ans, [10000 + d * d, 10000 - d, ans - 10, ans + 20], "Medium",
        f"{a} × {b} = (100 + {d})(100 - {d}) = 10000 - {d * d} = {ans}."
    )


def _expn_hard():
    t = random.choice([0, 1])
    if t == 0:
        k = random.randint(3, 7)
        ans = k ** 3 - 3 * k
        return _build_mcq(
            f"If x + 1/x = {k}, find the value of x³ + 1/x³.",
            ans, [k ** 3, k ** 3 + 3 * k, k ** 2 - 2, ans - 3], "Hard",
            f"x³ + 1/x³ = (x + 1/x)³ - 3(x + 1/x) = {k ** 3} - {3 * k} = {ans}."
        )
    s = random.randint(8, 16)
    p = random.randint(10, 25)
    ans = s * s - 2 * p
    return _build_mcq(
        f"If a + b = {s} and ab = {p}, find the value of a² + b².",
        ans, [s * s + 2 * p, s * s - p, s * s, ans + 10], "Hard",
        f"a² + b² = (a + b)² - 2ab = {s * s} - {2 * p} = {ans}."
    )


# =====================================================================
# 7. RATIO AND PROPORTION
# =====================================================================
def _ratio_easy():
    k = random.randint(2, 8)
    a, b = random.choice([(2, 3), (3, 4), (3, 5), (4, 5), (5, 7), (5, 8)])
    return _build_mcq(
        f"Express the ratio {a * k} : {b * k} in its simplest form.",
        f"{a} : {b}", [f"{b} : {a}", f"{a * 2} : {b * 2}", f"{a} : {b + 1}"], "Easy",
        f"Divide both terms by their HCF ({k}): {a * k}÷{k} : {b * k}÷{k} = {a} : {b}."
    )


def _ratio_medium():
    t = random.choice([0, 1])
    if t == 0:
        a, b = random.randint(2, 8), random.randint(2, 8)
        m = random.randint(2, 6)
        c = a * m
        d = b * m
        return _build_mcq(
            f"Find the fourth proportional to {a}, {b}, and {c}.",
            d, _num_distractors(d), "Medium",
            f"{a} : {b} :: {c} : x ⇒ {a}x = {b * c} ⇒ x = {d}."
        )
    p, q = random.randint(2, 6), random.randint(2, 6)
    if p == q:
        q += 1
    mp = p * q
    return _build_mcq(
        f"Find the mean proportional between {p * p} and {q * q}.",
        mp, _num_distractors(mp), "Medium",
        f"Mean proportional = √({p * p} × {q * q}) = {p} × {q} = {mp}."
    )


def _ratio_hard():
    a, b = random.randint(2, 5), random.randint(3, 7)
    if a == b:
        b += 1
    c = random.randint(2, 5)
    d = random.randint(3, 7)
    if c == d:
        d += 1
    # a:b and b:c (using c:d) -> a:b:c
    # Scale (a,b) by c and (c,d) by b -> a*c : b*c : b*d
    x, y, z = a * c, b * c, b * d
    g = math.gcd(x, math.gcd(y, z))
    x, y, z = x // g, y // g, z // g
    return _build_mcq(
        f"If a : b = {a} : {b} and b : c = {c} : {d}, find a : b : c in simplest form.",
        f"{x} : {y} : {z}",
        [f"{a} : {b} : {d}", f"{y} : {x} : {z}", f"{x} : {z} : {y}"],
        "Hard",
        f"Equalize the common term b to LCM({b}, {c}): a : b : c = {x} : {y} : {z}."
    )


# =====================================================================
# 8. PERCENTAGE AND ITS APPLICATION
# =====================================================================
def _pct_easy():
    p = random.choice([10, 15, 20, 25, 30, 40, 50, 75])
    base = random.randint(4, 25) * 20
    ans = (p * base) // 100
    return _build_mcq(
        f"What is {p}% of {base}?",
        ans, _num_distractors(ans, (-10, -5, 5, 10, 15, 20)), "Easy",
        f"({p}/100) × {base} = {ans}."
    )


def _pct_medium():
    t = random.choice([0, 1])
    if t == 0:
        cp = random.randint(4, 20) * 100
        pct = random.choice([10, 15, 20, 25])
        sp = cp * (100 + pct) // 100
        return _build_mcq(
            f"An item is bought for ₹{cp} and sold for ₹{sp}. Find the profit percentage.",
            f"{pct}%", [f"{pct + 5}%", f"{max(5, pct - 5)}%", f"{pct * 2}%"], "Medium",
            f"Profit = {sp} - {cp} = ₹{sp - cp}. Profit % = ({sp - cp}/{cp}) × 100 = {pct}%."
        )
    p = random.randint(2, 10) * 1000
    r = random.choice([5, 6, 8, 10, 12])
    yrs = random.choice([2, 3, 4])
    si = (p * r * yrs) // 100
    return _build_mcq(
        f"Find the Simple Interest on ₹{p} at {r}% per annum for {yrs} years.",
        f"₹{si}", [f"₹{si + 100}", f"₹{max(50, si - 100)}", f"₹{si // yrs}"], "Medium",
        f"SI = (P × R × T)/100 = ({p} × {r} × {yrs})/100 = ₹{si}."
    )


def _pct_hard():
    t = random.choice([0, 1])
    if t == 0:
        p = random.choice([5000, 8000, 10000, 12000, 15000, 20000])
        r = random.choice([5, 10, 12, 20])
        diff = p * (r * r) // 10000
        return _build_mcq(
            f"Find the difference between Compound Interest and Simple Interest on ₹{p} for 2 years at {r}% per annum.",
            f"₹{diff}", [f"₹{diff + 20}", f"₹{max(5, diff - 15)}", f"₹{diff * 2}"], "Hard",
            f"For 2 years, CI - SI = P(R/100)² = {p} × ({r}/100)² = ₹{diff}."
        )
    d1 = random.choice([10, 20, 25])
    d2 = random.choice([10, 15, 20])
    net = 100 - (100 - d1) * (100 - d2) // 100
    return _build_mcq(
        f"Find the single discount equivalent to two successive discounts of {d1}% and {d2}%.",
        f"{net}%", [f"{d1 + d2}%", f"{net - 2}%", f"{net + 3}%"], "Hard",
        f"On ₹100: price becomes {100 - d1} × {(100 - d2)/100:.2f} = ₹{100 - net}. Equivalent discount = {net}%."
    )


# =====================================================================
# 9. ALGEBRA PLAY
# =====================================================================
def _alg_easy():
    a = random.randint(2, 7)
    x_val = random.randint(2, 12)
    b = random.randint(3, 15)
    rhs = a * x_val - b
    return _build_mcq(
        f"Solve the linear equation: {a}x - {b} = {rhs}",
        f"x = {x_val}",
        [f"x = {x_val + 1}", f"x = {x_val - 1}", f"x = {x_val + 2}"],
        "Easy",
        f"{a}x = {rhs} + {b} = {a * x_val} ⇒ x = {x_val}."
    )


def _alg_medium():
    t = random.choice([0, 1])
    if t == 0:
        a = random.randint(5, 10)
        c = random.randint(2, a - 1)
        x_val = random.randint(2, 9)
        b = random.randint(1, 12)
        d = (a - c) * x_val + b
        return _build_mcq(
            f"Solve for x: {a}x + {b} = {c}x + {d}",
            f"x = {x_val}",
            [f"x = {x_val + 2}", f"x = {x_val - 1}", f"x = {x_val + 1}"],
            "Medium",
            f"({a} - {c})x = {d} - {b} ⇒ {a - c}x = {(a - c) * x_val} ⇒ x = {x_val}."
        )
    r1 = random.randint(2, 8)
    r2 = random.randint(2, 8)
    if r1 == r2:
        r2 += 1
    b_coef = r1 + r2
    c_coef = r1 * r2
    return _build_mcq(
        f"Factorise: x² - {b_coef}x + {c_coef}",
        f"(x - {r1})(x - {r2})",
        [f"(x + {r1})(x + {r2})", f"(x - {r1})(x + {r2})", f"(x - {r1 + 1})(x - {r2})"],
        "Medium",
        f"Two numbers adding to -{b_coef} and multiplying to +{c_coef} are -{r1} and -{r2}: (x - {r1})(x - {r2})."
    )


def _alg_hard():
    x_val = random.randint(2, 6)
    a = random.randint(2, 5)
    b = random.randint(1, 5)
    c = random.randint(1, 5)
    val = a * (x_val ** 2) - b * x_val + c
    # Find remainder when ax^2 - bx + d is divided by (x - x_val) -> remainder = val
    return _build_mcq(
        f"Find the remainder when P(x) = {a}x² - {b}x + {c} is divided by (x - {x_val}).",
        val, _num_distractors(val, (-4, -2, 2, 4, 6)), "Hard",
        f"By the Remainder Theorem, remainder = P({x_val}) = {a}({x_val}²) - {b}({x_val}) + {c} = {val}."
    )


# =====================================================================
# 10. EXPLORING SOME GEOMETRIC THEMES
# =====================================================================
def _geom_easy():
    a = random.randint(35, 80)
    b = random.randint(35, 80)
    ext = a + b
    return _build_mcq(
        f"In a triangle, two interior angles are {a}° and {b}°. What is the exterior angle at the third vertex?",
        f"{ext}°", [f"{180 - ext}°", f"{ext + 10}°", f"{ext - 10}°"], "Easy",
        f"Exterior angle = sum of the two opposite interior angles = {a}° + {b}° = {ext}°."
    )


def _geom_medium():
    t = random.choice([0, 1])
    if t == 0:
        f = random.choice([6, 8, 10, 12, 14, 20])
        v = random.choice([6, 8, 10, 12, 16])
        e = f + v - 2
        return _build_mcq(
            f"A polyhedron has {f} faces and {v} vertices. Using Euler's formula, find the number of edges.",
            e, _num_distractors(e, (-2, -1, 1, 2, 4)), "Medium",
            f"Euler's formula: F + V - E = 2 ⇒ E = {f} + {v} - 2 = {e}."
        )
    a = random.randint(25, 75)
    return _build_mcq(
        f"Find the supplement of the complement of a {a}° angle.",
        f"{90 + a}°", [f"{90 - a}°", f"{180 - a}°", f"{90 + a + 10}°"], "Medium",
        f"Complement = 90° - {a}° = {90 - a}°. Supplement = 180° - {90 - a}° = {90 + a}°."
    )


def _geom_hard():
    a_deg = random.randrange(40, 100, 2)
    ans = 90 + a_deg // 2
    return _build_mcq(
        f"In △ABC, the bisectors of ∠B and ∠C meet at I. If ∠A = {a_deg}°, find ∠BIC.",
        f"{ans}°", [f"{180 - a_deg}°", f"{90 - a_deg // 2}°", f"{ans + 10}°"], "Hard",
        f"∠BIC = 90° + ∠A/2 = 90° + {a_deg // 2}° = {ans}°."
    )


# =====================================================================
# 11. PYTHAGORAS THEOREM
# =====================================================================
_TRIPLETS = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (9, 40, 41)]


def _pyth_easy():
    base = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
    k = random.randint(1, 3)
    a, b, c = base[0] * k, base[1] * k, base[2] * k
    return _build_mcq(
        f"A right-angled triangle has legs of lengths {a} cm and {b} cm. Find its hypotenuse.",
        f"{c} cm", [f"{c + 2} cm", f"{c - 1} cm", f"{a + b} cm"], "Easy",
        f"c = √({a}² + {b}²) = √({a*a + b*b}) = {c} cm."
    )


def _pyth_medium():
    base = random.choice(_TRIPLETS[:4])
    k = random.randint(1, 3)
    a, b, c = base[0] * k, base[1] * k, base[2] * k
    return _build_mcq(
        f"A {c} m ladder reaches a window {b} m above the ground. How far is the foot of the ladder from the wall?",
        f"{a} m", [f"{c - b} m", f"{a + 2} m", f"{a + 4} m"], "Medium",
        f"Distance = √({c}² - {b}²) = √({c*c - b*b}) = {a} m."
    )


def _pyth_hard():
    base = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
    k = random.randint(1, 2)
    a, b, c = base[0] * k, base[1] * k, base[2] * k
    d1, d2 = 2 * a, 2 * b
    area = (d1 * d2) // 2
    return _build_mcq(
        f"A rhombus has side {c} cm and one diagonal {d1} cm. Find the area of the rhombus.",
        f"{area} cm²", [f"{area // 2} cm²", f"{c * d1} cm²", f"{area + 24} cm²"], "Hard",
        f"Half-diagonal = {a} cm ⇒ other half-diagonal = √({c}² - {a}²) = {b} cm ⇒ d₂ = {d2} cm. Area = (1/2)×{d1}×{d2} = {area} cm²."
    )


# =====================================================================
# 12. DIRECT AND INVERSE PROPORTION
# =====================================================================
def _prop_easy():
    unit_cost = random.randint(12, 35)
    n1 = random.randint(4, 9)
    n2 = random.randint(3, 12)
    if n1 == n2:
        n2 += 2
    return _build_mcq(
        f"If the cost of {n1} notebooks is ₹{n1 * unit_cost}, what is the cost of {n2} such notebooks?",
        f"₹{n2 * unit_cost}",
        [f"₹{(n2 + 1) * unit_cost}", f"₹{max(10, (n2 - 1) * unit_cost)}", f"₹{n2 * unit_cost + 15}"],
        "Easy",
        f"Cost of 1 notebook = ₹{unit_cost}. Cost of {n2} notebooks = {n2} × {unit_cost} = ₹{n2 * unit_cost}."
    )


def _prop_medium():
    w1, d1 = random.choice([(6, 10), (8, 15), (12, 10), (15, 16), (10, 18)])
    total = w1 * d1
    divs = [d for d in range(4, 25) if total % d == 0 and d != w1]
    w2 = random.choice(divs)
    d2 = total // w2
    return _build_mcq(
        f"If {w1} workers can finish a task in {d1} days, how many days will {w2} workers take?",
        f"{d2} days", [f"{d2 + 2} days", f"{max(1, d2 - 2)} days", f"{d1 + 4} days"], "Medium",
        f"Inverse proportion: {w1} × {d1} = {w2} × d ⇒ d = {total} ÷ {w2} = {d2} days."
    )


def _prop_hard():
    n1 = random.choice([200, 300, 400, 500])
    total_days = random.randint(25, 40)
    passed = random.randint(5, 10)
    rem_days = total_days - passed
    # pick extra so (n1 * rem_days) divisible by (n1 + extra)
    options_extra = [e for e in (100, 150, 200, 250, 300) if (n1 * rem_days) % (n1 + e) == 0]
    if not options_extra:
        n1, total_days, passed, extra = 400, 30, 6, 200
        rem_days = 24
    else:
        extra = random.choice(options_extra)
    ans = (n1 * rem_days) // (n1 + extra)
    return _build_mcq(
        f"A camp of {n1} students has food for {total_days} days. After {passed} days, {extra} more students join. For how many more days will the remaining food last?",
        f"{ans} days", [f"{ans + 3} days", f"{max(1, ans - 2)} days", f"{rem_days} days"], "Hard",
        f"Remaining food serves {n1} students for {rem_days} days. With {n1 + extra} students: ({n1} × {rem_days}) ÷ {n1 + extra} = {ans} days."
    )


# =====================================================================
# 13. AREA OF POLYGON
# =====================================================================
def _area_easy():
    a = random.randint(6, 16)
    b = random.randint(a + 2, 24)
    h = random.randrange(4, 14, 2)
    area = (a + b) * h // 2
    return _build_mcq(
        f"Find the area of a trapezium with parallel sides {a} cm and {b} cm, and height {h} cm.",
        f"{area} cm²", [f"{area * 2} cm²", f"{area + h} cm²", f"{(a + b) * 2} cm²"], "Easy",
        f"Area = (1/2) × ({a} + {b}) × {h} = {area} cm²."
    )


def _area_medium():
    d1 = random.randrange(8, 22, 2)
    d2 = random.randrange(10, 28, 2)
    area = (d1 * d2) // 2
    return _build_mcq(
        f"The area of a rhombus is {area} cm² and one diagonal is {d1} cm. Find the other diagonal.",
        f"{d2} cm", [f"{d2 // 2} cm", f"{d2 + 4} cm", f"{max(2, d2 - 4)} cm"], "Medium",
        f"(1/2) × {d1} × d₂ = {area} ⇒ d₂ = {2 * area} ÷ {d1} = {d2} cm."
    )


def _area_hard():
    l = random.randint(20, 45)
    b = random.randint(14, l - 2)
    w = random.randint(2, 4)
    path_area = (l + 2 * w) * (b + 2 * w) - (l * b)
    return _build_mcq(
        f"A rectangular park {l} m × {b} m has a {w} m wide path running all around OUTSIDE it. Find the area of the path.",
        f"{path_area} m²",
        [f"{path_area - 4 * w * w} m²", f"{path_area + 20} m²", f"{2 * (l + b) * w} m²"],
        "Hard",
        f"Outer area = {l + 2*w} × {b + 2*w} = {(l + 2*w)*(b + 2*w)} m². Path = {(l + 2*w)*(b + 2*w)} - {l*b} = {path_area} m²."
    )


# =====================================================================
# 14. STATISTICS AND DATA VISUALISATION
# =====================================================================
def _stat_easy():
    mean = random.randint(14, 30)
    d1, d2 = random.randint(2, 6), random.randint(1, 5)
    vals = [mean - d1, mean - d2, mean, mean + d2, mean + d1]
    random.shuffle(vals)
    return _build_mcq(
        f"Find the mean (average) of the numbers: {', '.join(map(str, vals))}.",
        mean, _num_distractors(mean), "Easy",
        f"Sum = {sum(vals)}. Mean = {sum(vals)} ÷ 5 = {mean}."
    )


def _stat_medium():
    t = random.choice([0, 1])
    if t == 0:
        total = random.choice([360, 720, 1080, 1440])
        ang = random.choice([30, 45, 60, 72, 90, 120, 150])
        count = total * ang // 360
        return _build_mcq(
            f"In a pie chart of {total} students, a sector has central angle {ang}°. How many students does it represent?",
            count, _num_distractors(count, (-30, -15, 15, 30, 45)), "Medium",
            f"Students = ({ang}° / 360°) × {total} = {count}."
        )
    r, b, g = random.randint(2, 5), random.randint(3, 6), random.randint(2, 5)
    tot = r + b + g
    prob = Fraction(b + g, tot)
    return _build_mcq(
        f"A bag has {r} red, {b} blue, and {g} green balls. What is the probability of drawing a ball that is NOT red?",
        _fmt_frac(prob),
        [_fmt_frac(Fraction(r, tot)), _fmt_frac(Fraction(b, tot)), _fmt_frac(Fraction(g, tot))],
        "Medium",
        f"Total = {tot}, non-red = {b + g}. Probability = {b + g}/{tot} = {_fmt_frac(prob)}."
    )


def _stat_hard():
    n = random.choice([8, 10, 12, 15, 20])
    old_mean = random.randint(20, 50)
    delta = random.choice([2, 3, 4, -2, -3])
    wrong_val = random.randint(30, 70)
    correct_val = wrong_val + n * delta
    new_mean = old_mean + delta
    return _build_mcq(
        f"The mean of {n} observations was {old_mean}. Later one value {correct_val} was found to have been misread as {wrong_val}. Find the correct mean.",
        new_mean, _num_distractors(new_mean), "Hard",
        f"Correction = {correct_val} - {wrong_val} = {n * delta}. Mean changes by {n * delta} ÷ {n} = {delta}, giving {new_mean}."
    )


# =====================================================================
# 15. FRACTIONS AND DECIMALS (Class 10 / general math)
# =====================================================================
def _frac_easy():
    a = random.randint(12, 48) / 10
    b = random.randint(11, 39) / 10
    ans = round(a + b, 2)
    return _build_mcq(
        f"Evaluate: {a:.1f} + {b:.1f}",
        f"{ans:.1f}", [f"{ans + 1:.1f}", f"{max(0.1, ans - 0.5):.1f}", f"{ans + 0.2:.1f}"], "Easy",
        f"{a:.1f} + {b:.1f} = {ans:.1f}."
    )


def _frac_medium():
    q = random.randint(3, 12)
    d = random.randint(2, 9) / 10
    dividend = round(q * d, 2)
    return _build_mcq(
        f"What is {dividend} ÷ {d:.1f}?",
        q, _num_distractors(q), "Medium",
        f"Multiply both by 10: {round(dividend * 10, 1)} ÷ {round(d * 10, 1)} = {q}."
    )


def _frac_hard():
    f1 = Fraction(random.randint(2, 5), random.choice([3, 4, 5, 6]))
    f2 = Fraction(random.randint(1, 4), random.choice([3, 5, 6]))
    f3 = Fraction(random.randint(1, 3), random.choice([2, 4, 5]))
    ans = f1 * f2 + f3
    return _build_mcq(
        f"Evaluate in simplest form: ({_fmt_frac(f1)} × {_fmt_frac(f2)}) + {_fmt_frac(f3)}",
        _fmt_frac(ans),
        [_fmt_frac(ans + Fraction(1, 2)), _fmt_frac(f1 + f2 + f3), _fmt_frac(abs(ans - Fraction(1, 3)) or Fraction(1, 5))],
        "Hard",
        f"{_fmt_frac(f1)} × {_fmt_frac(f2)} = {_fmt_frac(f1 * f2)}. Adding {_fmt_frac(f3)} gives {_fmt_frac(ans)}."
    )


TOPIC_GENERATORS: Dict[str, Dict[str, List[Callable[[], dict]]]] = {
    "squares_and_cubes": {"Easy": [_sq_easy], "Medium": [_sq_medium], "Hard": [_sq_hard]},
    "exponents": {"Easy": [_exp_easy], "Medium": [_exp_medium], "Hard": [_exp_hard]},
    "number_system": {"Easy": [_numsys_easy], "Medium": [_numsys_medium], "Hard": [_numsys_hard]},
    "quadrilaterals": {"Easy": [_quad_easy], "Medium": [_quad_medium], "Hard": [_quad_hard]},
    "playing_with_number": {"Easy": [_pwn_easy], "Medium": [_pwn_medium], "Hard": [_pwn_hard]},
    "expansions": {"Easy": [_expn_easy], "Medium": [_expn_medium], "Hard": [_expn_hard]},
    "direct_and_inverse_proportion": {"Easy": [_prop_easy], "Medium": [_prop_medium], "Hard": [_prop_hard]},
    "ratio_and_proportion": {"Easy": [_ratio_easy], "Medium": [_ratio_medium], "Hard": [_ratio_hard]},
    "percentage": {"Easy": [_pct_easy], "Medium": [_pct_medium], "Hard": [_pct_hard]},
    "algebra_play": {"Easy": [_alg_easy], "Medium": [_alg_medium], "Hard": [_alg_hard]},
    "geometric_themes": {"Easy": [_geom_easy], "Medium": [_geom_medium], "Hard": [_geom_hard]},
    "pythagoras_theorem": {"Easy": [_pyth_easy], "Medium": [_pyth_medium], "Hard": [_pyth_hard]},
    "area_of_polygon": {"Easy": [_area_easy], "Medium": [_area_medium], "Hard": [_area_hard]},
    "statistics": {"Easy": [_stat_easy], "Medium": [_stat_medium], "Hard": [_stat_hard]},
    "fractions_and_decimals": {"Easy": [_frac_easy], "Medium": [_frac_medium], "Hard": [_frac_hard]},
}


def match_math_topic(subject_name: Optional[str], chapter_name: Optional[str]) -> Optional[str]:
    """Match a math subject + chapter name across any class to a dynamic generator key."""
    subj = (subject_name or "").strip().lower()
    if "math" not in subj:
        return None
    ch = (chapter_name or "").strip().lower()
    if not ch:
        return None

    # Order matters: check more specific phrases before broader keywords
    rules = [
        ("direct_and_inverse_proportion", ("direct", "inverse")),
        ("squares_and_cubes", ("square", "cube")),
        ("exponents", ("exponent", "power")),
        ("number_system", ("number system", "rational number")),
        ("quadrilaterals", ("quadrilateral",)),
        ("playing_with_number", ("playing with number",)),
        ("expansions", ("expansion", "identit")),
        ("ratio_and_proportion", ("ratio", "proportion")),
        ("percentage", ("percent", "profit", "interest")),
        ("algebra_play", ("algebra", "linear equation")),
        ("geometric_themes", ("geometric", "symmetry", "solid", "euler")),
        ("pythagoras_theorem", ("pythagoras",)),
        ("area_of_polygon", ("area", "polygon", "mensuration")),
        ("statistics", ("statistic", "data", "visualisation", "probability")),
        ("fractions_and_decimals", ("fraction", "decimal")),
    ]
    for topic_key, keywords in rules:
        if any(kw in ch for kw in keywords):
            return topic_key
    return None


def generate_questions_for_topic(
    topic_key: str,
    hard_count: int,
    medium_count: int,
    easy_count: int,
    exclude_norms: Optional[set] = None,
) -> List[dict]:
    """Generate fresh unique questions for the requested difficulty counts."""
    buckets = TOPIC_GENERATORS.get(topic_key)
    if not buckets:
        return []

    seen = set(exclude_norms or set())
    results: List[dict] = []

    for diff_label, target in (("Hard", hard_count), ("Medium", medium_count), ("Easy", easy_count)):
        gens = buckets.get(diff_label, [])
        if not gens or target <= 0:
            continue
        created_in_bucket = 0
        attempts = 0
        max_attempts = target * 12
        while created_in_bucket < target and attempts < max_attempts:
            gen_fn = gens[attempts % len(gens)]
            attempts += 1
            q = gen_fn()
            norm = _norm_text(q["text"])
            if norm in seen:
                continue
            seen.add(norm)
            results.append(q)
            created_in_bucket += 1

    return results
