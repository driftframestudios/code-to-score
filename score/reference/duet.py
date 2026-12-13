"""Excerpted from Two parts, one downbeat under Apache-2.0.

Keep the inputs and independent conditions. Window Seat supplies the arrangement.
"""

GUITAR = (0, 3, 6)
PLUCKS = (1, 4, 7)


def earlier(plucks):
    return tuple(i - 1 for i in plucks)


def voices(slot, guitar, plucks):
    """Each test can contribute a note.

    >>> tuple(voices(0, GUITAR, PLUCKS))
    ('guitar',)
    >>> tuple(voices(0, GUITAR, earlier(PLUCKS)))
    ('guitar', 'pluck')
    """
    if slot in guitar:
        yield "guitar"
    if slot in plucks:
        yield "pluck"
