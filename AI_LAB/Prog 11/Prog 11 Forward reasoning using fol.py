
import re


def parse_predicate(s):
    s = s.strip()
    match = re.match(r'(\w+)\s*\((.*?)\)', s)

    if not match:
        raise ValueError("Invalid predicate: " + s)

    name = match.group(1)
    args = [x.strip() for x in match.group(2).split(",")]

    return (name, args)


def is_variable(x):
    return x.isalpha() and x[0].islower()


def apply_substitution(predicate, substitution):
    name, args = predicate
    new_args = []

    for arg in args:
        while arg in substitution:
            arg = substitution[arg]
        new_args.append(arg)

    return (name, new_args)


def unify(p1, p2, substitution=None):
    if substitution is None:
        substitution = {}

    p1 = apply_substitution(p1, substitution)
    p2 = apply_substitution(p2, substitution)

    if p1[0] != p2[0] or len(p1[1]) != len(p2[1]):
        return None

    for a, b in zip(p1[1], p2[1]):

        a = apply_substitution(("temp", [a]), substitution)[1][0]
        b = apply_substitution(("temp", [b]), substitution)[1][0]

        if a == b:
            continue

        if is_variable(a):
            substitution[a] = b

        elif is_variable(b):
            substitution[b] = a

        else:
            return None

    return substitution


def find_matches(premises, known_facts):
    substitutions = [{}]

    for premise in premises:
        updated = []

        for theta in substitutions:
            p = apply_substitution(premise, theta)

            for fact in known_facts:
                result = unify(p, fact, theta.copy())

                if result is not None:
                    updated.append(result)

        substitutions = updated

        if not substitutions:
            return []

    return substitutions


def format_predicate(predicate):
    name, args = predicate
    return name + "(" + ", ".join(args) + ")"


def forward_chain(facts, rules, query):

    known_facts = list(facts)
    query = parse_predicate(query)

    print("\nInitial Knowledge Base:")

    for fact in known_facts:
        print(" ", format_predicate(fact))

    print("\nForward Reasoning:")

    if query in known_facts:
        print("\nQuery is already present in the knowledge base.")
        print("PROVED")
        return True, known_facts

    while True:
        new_fact_added = False

        for rule_name, premises, conclusion in rules:

            substitutions = find_matches(
                premises,
                known_facts
            )

            for theta in substitutions:

                new_fact = apply_substitution(
                    conclusion,
                    theta
                )

                if new_fact not in known_facts:

                    known_facts.append(new_fact)
                    new_fact_added = True

                    print(
                        rule_name,
                        "derived:",
                        format_predicate(new_fact)
                    )

                    if new_fact == query:
                        print("\nQuery:", format_predicate(query))
                        print("PROVED")
                        return True, known_facts

        if query in known_facts:
            print("\nQuery:", format_predicate(query))
            print("PROVED")
            return True, known_facts

        if not new_fact_added:
            break

    print("\nQuery:", format_predicate(query))
    print("NOT PROVED")

    return False, known_facts


def run_test_case(number, facts, rules, query):

    print("\n===================================")
    print("TEST CASE", number)
    print("===================================")

    print("\nQuery:", query)

    result, known_facts = forward_chain(
        facts,
        rules,
        query
    )

    print("\nAll Known Facts:")

    for fact in known_facts:
        print(format_predicate(fact))

    return result


if __name__ == "__main__":

    run_test_case(
        1,
        [
            parse_predicate("Human(Socrates)")
        ],
        [
            (
                "R1",
                [parse_predicate("Human(x)")],
                parse_predicate("Mortal(x)")
            )
        ],
        "Mortal(Socrates)"
    )

    run_test_case(
        2,
        [
            parse_predicate("Parent(John, Mary)")
        ],
        [
            (
                "R1",
                [parse_predicate("Parent(x, y)")],
                parse_predicate("Ancestor(x, y)")
            )
        ],
        "Ancestor(John, Mary)"
    )

    run_test_case(
        3,
        [
            parse_predicate("Parent(John, Mary)"),
            parse_predicate("Parent(Mary, Alice)")
        ],
        [
            (
                "R1",
                [parse_predicate("Parent(x, y)")],
                parse_predicate("Ancestor(x, y)")
            ),
            (
                "R2",
                [
                    parse_predicate("Parent(x, y)"),
                    parse_predicate("Ancestor(y, z)")
                ],
                parse_predicate("Ancestor(x, z)")
            )
        ],
        "Ancestor(John, Alice)"
    )

    run_test_case(
        4,
        [
            parse_predicate("Student(Ravi)"),
            parse_predicate("Enrolled(Ravi)")
        ],
        [
            (
                "R1",
                [parse_predicate("Student(x)")],
                parse_predicate("Person(x)")
            )
        ],
        "Student(Ravi)"
    )

    run_test_case(
        5,
        [
            parse_predicate("Human(Plato)")
        ],
        [
            (
                "R1",
                [parse_predicate("Human(x)")],
                parse_predicate("Mortal(x)")
            )
        ],
        "Doctor(Plato)"
    )
