
import re
import itertools

counter = itertools.count(1)


def tokenize(s):
    pattern = r'<->|->|[A-Za-z_][A-Za-z_0-9]*|[()&,|~!∀∃.]'
    return re.findall(pattern, s.replace(" ", ""))


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def eat(self, token=None):
        t = self.peek()
        if t is None:
            raise ValueError("Unexpected end of input")
        if token is not None and t != token:
            raise ValueError(f"Expected {token}, got {t}")
        self.pos += 1
        return t

    def parse(self):
        result = self.expression()
        if self.peek() is not None:
            raise ValueError("Unexpected token: " + self.peek())
        return result

    def expression(self):
        left = self.disjunction()

        while self.peek() in ("->", "<->"):
            op = self.eat()
            right = self.disjunction()
            left = (op, left, right)

        return left

    def disjunction(self):
        left = self.conjunction()

        while self.peek() == "|":
            self.eat("|")
            right = self.conjunction()
            left = ("|", left, right)

        return left

    def conjunction(self):
        left = self.unary()

        while self.peek() == "&":
            self.eat("&")
            right = self.unary()
            left = ("&", left, right)

        return left

    def unary(self):
        t = self.peek()

        if t in ("~", "!"):
            self.eat()
            return ("not", self.unary())

        if t in ("∀", "∃"):
            op = self.eat()
            var = self.eat()

            if self.peek() == ".":
                self.eat(".")

            return (op, var, self.expression())

        if t == "(":
            self.eat("(")
            result = self.expression()
            self.eat(")")
            return result

        return self.predicate()

    def predicate(self):
        name = self.eat()

        if self.peek() == "(":
            self.eat("(")
            args = []

            while self.peek() != ")":
                args.append(self.eat())

                if self.peek() == ",":
                    self.eat(",")
                elif self.peek() != ")":
                    raise ValueError("Invalid predicate arguments")

            self.eat(")")
            return ("pred", name, args)

        return ("pred", name, [])


def eliminate_implications(f):
    if not isinstance(f, tuple):
        return f

    op = f[0]

    if op == "->":
        a = eliminate_implications(f[1])
        b = eliminate_implications(f[2])
        return ("|", ("not", a), b)

    if op == "<->":
        a = eliminate_implications(f[1])
        b = eliminate_implications(f[2])

        return (
            "&",
            ("|", ("not", a), b),
            ("|", ("not", b), a)
        )

    if op in ("∀", "∃"):
        return (op, f[1], eliminate_implications(f[2]))

    if op == "not":
        return ("not", eliminate_implications(f[1]))

    return (
        op,
        eliminate_implications(f[1]),
        eliminate_implications(f[2])
    )


def move_negations(f, neg=False):
    if f[0] == "pred":
        return ("not", f) if neg else f

    op = f[0]

    if op == "not":
        return move_negations(f[1], not neg)

    if op in ("∀", "∃"):
        if neg:
            op = "∃" if op == "∀" else "∀"

        return (op, f[1], move_negations(f[2], neg))

    if op in ("&", "|"):
        if neg:
            op = "|" if op == "&" else "&"

        return (
            op,
            move_negations(f[1], neg),
            move_negations(f[2], neg)
        )

    return f


def standardize(f, env=None):
    if env is None:
        env = {}

    if not isinstance(f, tuple):
        return f

    op = f[0]

    if op in ("∀", "∃"):
        old = f[1]
        new = old + "_" + str(next(counter))

        new_env = env.copy()
        new_env[old] = new

        return (op, new, standardize(f[2], new_env))

    if op == "pred":
        return (
            "pred",
            f[1],
            [env.get(x, x) for x in f[2]]
        )

    if op == "not":
        return ("not", standardize(f[1], env))

    return (
        op,
        standardize(f[1], env.copy()),
        standardize(f[2], env.copy())
    )


def prenex(f):
    if not isinstance(f, tuple):
        return [], f

    op = f[0]

    if op in ("∀", "∃"):
        q, matrix = prenex(f[2])
        return [(op, f[1])] + q, matrix

    if op in ("&", "|"):
        q1, m1 = prenex(f[1])
        q2, m2 = prenex(f[2])
        return q1 + q2, (op, m1, m2)

    return [], f


def substitute(f, var, term):
    if not isinstance(f, tuple):
        return f

    if f[0] == "pred":
        args = [
            term if x == var else x
            for x in f[2]
        ]
        return ("pred", f[1], args)

    if f[0] == "not":
        return ("not", substitute(f[1], var, term))

    if f[0] in ("∀", "∃"):
        if f[1] == var:
            return f

        return (f[0], f[1], substitute(f[2], var, term))

    return (
        f[0],
        substitute(f[1], var, term),
        substitute(f[2], var, term)
    )


def skolemize(f, universals=None):
    if universals is None:
        universals = []

    if not isinstance(f, tuple):
        return f

    op = f[0]

    if op == "∃":
        var = f[1]

        if universals:
            skolem = "f" + str(next(counter))
            term = skolem + "(" + ",".join(universals) + ")"
        else:
            term = "c" + str(next(counter))

        return skolemize(
            substitute(f[2], var, term),
            universals
        )

    if op == "∀":
        return skolemize(f[2], universals + [f[1]])

    if op == "pred":
        return f

    if op == "not":
        return ("not", skolemize(f[1], universals))

    return (
        op,
        skolemize(f[1], universals),
        skolemize(f[2], universals)
    )


def drop_universal(f):
    if not isinstance(f, tuple):
        return f

    if f[0] == "∀":
        return drop_universal(f[2])

    if f[0] in ("pred",):
        return f

    if f[0] == "not":
        return ("not", drop_universal(f[1]))

    return (
        f[0],
        drop_universal(f[1]),
        drop_universal(f[2])
    )


def distribute(f):
    if not isinstance(f, tuple) or f[0] in ("pred", "not"):
        return f

    op = f[0]
    a = distribute(f[1])
    b = distribute(f[2])

    if op == "|":
        if isinstance(a, tuple) and a[0] == "&":
            return distribute((
                "&",
                ("|", a[1], b),
                ("|", a[2], b)
            ))

        if isinstance(b, tuple) and b[0] == "&":
            return distribute((
                "&",
                ("|", a, b[1]),
                ("|", a, b[2])
            ))

    return (op, a, b)


def simplify(f):
    if not isinstance(f, tuple):
        return f

    if f[0] in ("pred", "not"):
        return f

    a = simplify(f[1])
    b = simplify(f[2])

    if f[0] == "&" and a == b:
        return a

    if f[0] == "|" and a == b:
        return a

    return (f[0], a, b)


def display(f):
    if not isinstance(f, tuple):
        return str(f)

    if f[0] == "pred":
        if f[2]:
            return f[1] + "(" + ", ".join(f[2]) + ")"
        return f[1]

    if f[0] == "not":
        return "¬" + display(f[1])

    if f[0] == "&":
        return "(" + display(f[1]) + " ∧ " + display(f[2]) + ")"

    if f[0] == "|":
        return "(" + display(f[1]) + " ∨ " + display(f[2]) + ")"

    return str(f)


def build_prenex(quantifiers, matrix):
    for op, var in reversed(quantifiers):
        matrix = (op, var, matrix)

    return matrix


def convert_to_cnf(expression):
    global counter
    counter = itertools.count(1)

    print("\nInput:", expression)

    tokens = tokenize(expression)
    formula = Parser(tokens).parse()

    formula = eliminate_implications(formula)
    formula = move_negations(formula)
    formula = standardize(formula)

    quantifiers, matrix = prenex(formula)

    matrix = skolemize(build_prenex(quantifiers, matrix))

    matrix = drop_universal(matrix)
    matrix = distribute(matrix)
    matrix = simplify(matrix)

    result = display(matrix)

    print("CNF:", result)
    return result


if __name__ == "__main__":

    test_cases = [
        "P(x) -> Q(x)",
        "~(P(x) & Q(x))",
        "∀x ∃y. Loves(x,y)",
        "∀x. (P(x) -> ∃y. (Q(y) & R(x,y)))",
        "P(x) <-> Q(x)"
    ]

    for i, test in enumerate(test_cases, 1):
        print("\n==============================")
        print("TEST CASE", i)
        print("==============================")
        convert_to_cnf(test)
