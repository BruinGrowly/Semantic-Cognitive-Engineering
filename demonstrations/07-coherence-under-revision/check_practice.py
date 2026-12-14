"""Audit the public exercise by enumerating observed answers, without any model calls."""

from itertools import product


def signature(state, threshold, updates):
    """Return the initial answer followed by answers to each single message."""
    answers = [sum(state) >= threshold]
    for index, value in updates:
        after = state[:index] + (value,) + state[index + 1:]
        answers.append(sum(after) >= threshold)
    return tuple(answers)


def count_states(size, threshold, targets):
    updates = tuple(product(range(size), targets))
    return len({
        signature(state, threshold, updates)
        for state in product((0, 1), repeat=size)
    })


def check(actual, expected, description):
    if actual != expected:
        raise ValueError(f"{description}: expected {expected}, observed {actual}")
    print(f"{description}: {actual}")


def main():
    check(count_states(4, 3, ()), 2, "Exhibition, current display")
    check(count_states(4, 3, (0, 1)), 12, "Exhibition, up to one named update")
    for name, case, expected in [
        ("AB", (1, 1, 0, 0), (False, False)),
        ("AC", (1, 0, 1, 0), (False, True)),
    ]:
        check(signature(case, 3, [(1, 1)]), expected, f"{name}, set B complete")

    compatible = [state for state in product((0, 1), repeat=4) if sum(state) < 3]
    answers = {signature(state, 3, [(0, 1)])[1] for state in compatible}
    check(answers, {False, True}, "Possible displays after setting A complete")
    check(all(signature(state, 3, [(0, 1)])[1] == (sum(state[1:]) >= 2)
              for state in compatible), True, "B/C/D observation is sufficient")
    check(count_states(2, 1, (1,)), 2, "Archive X, set online")
    check(count_states(2, 1, (0,)), 4, "Archive Y, set offline")


if __name__ == "__main__":
    main()
