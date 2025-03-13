from tree_sitter import Point

CFG = [
    (
        {
            "id": "139919337916720",
            "type": "function_definition",
            "start": Point(row=2, column=0),
            "end": Point(row=29, column=1),
            "is_branch": False,
            "text": "fibonacci",
        },
        [],
    ),
    (
        {
            "id": "139919337567216",
            "type": "if_statement",
            "start": Point(row=3, column=4),
            "end": Point(row=5, column=5),
            "is_branch": True,
            "text": "if (($n <= 1))",
        },
        [("139919337916720", "")],
    ),
    (
        {
            "id": "139919337566928",
            "type": "return_statement",
            "start": Point(row=4, column=8),
            "end": Point(row=4, column=18),
            "is_branch": False,
            "text": "return $n;",
        },
        [("139919337567216", "True")],
    ),
    (
        {
            "id": "139919337568368",
            "type": "expression_statement",
            "start": Point(row=7, column=4),
            "end": Point(row=7, column=11),
            "is_branch": False,
            "text": "$a = 0;",
        },
        [("139919337567216", "False")],
    ),
    (
        {
            "id": "139919337569616",
            "type": "expression_statement",
            "start": Point(row=8, column=4),
            "end": Point(row=8, column=11),
            "is_branch": False,
            "text": "$b = 1;",
        },
        [("139919337568368", "")],
    ),
    (
        {
            "id": "139919337915376",
            "type": "for_statement",
            "start": Point(row=10, column=4),
            "end": Point(row=26, column=5),
            "is_branch": True,
            "text": "for (for($i = 2;$i <= $n;$i++)",
        },
        [("139919337569616", "")],
    ),
    (
        {
            "id": "139919337902448",
            "type": "expression_statement",
            "start": Point(row=11, column=8),
            "end": Point(row=11, column=24),
            "is_branch": False,
            "text": "$temp = $a + $b;",
        },
        [("139919337915376", "True")],
    ),
    (
        {
            "id": "139919337912048",
            "type": "if_statement",
            "start": Point(row=12, column=8),
            "end": Point(row=23, column=9),
            "is_branch": True,
            "text": "if (($temp % 5 == 0))",
        },
        [("139919337902448", "")],
    ),
    (
        {
            "id": "139919337904368",
            "type": "continue_statement",
            "start": Point(row=13, column=12),
            "end": Point(row=13, column=21),
            "is_branch": False,
            "text": "continue;",
        },
        [("139919337912048", "True")],
    ),
    (
        {
            "id": "139919337911856",
            "type": "if_statement",
            "start": Point(row=15, column=13),
            "end": Point(row=23, column=9),
            "is_branch": True,
            "text": "if (($temp %2 == 0))",
        },
        [("139919337912048", "False")],
    ),
    (
        {
            "id": "139919337907824",
            "type": "expression_statement",
            "start": Point(row=16, column=12),
            "end": Point(row=16, column=30),
            "is_branch": False,
            "text": "$temp = $temp * 2;",
        },
        [("139919337911856", "True")],
    ),
    (
        {
            "id": "139919337911664",
            "type": "if_statement",
            "start": Point(row=18, column=13),
            "end": Point(row=23, column=9),
            "is_branch": True,
            "text": "if (($temp > 100))",
        },
        [("139919337911856", "False")],
    ),
    (
        {
            "id": "139919337909360",
            "type": "break_statement",
            "start": Point(row=19, column=12),
            "end": Point(row=19, column=18),
            "is_branch": False,
            "text": "break;",
        },
        [("139919337911664", "True")],
    ),
    (
        {
            "id": "139919337911280",
            "type": "expression_statement",
            "start": Point(row=22, column=12),
            "end": Point(row=22, column=30),
            "is_branch": False,
            "text": "$temp = $temp * 3;",
        },
        [("139919337911664", "False")],
    ),
    (
        {
            "id": "139919337913488",
            "type": "expression_statement",
            "start": Point(row=24, column=8),
            "end": Point(row=24, column=16),
            "is_branch": False,
            "text": "$a = $b;",
        },
        [("139919337907824", ""), ("139919337911280", "")],
    ),
    (
        {
            "id": "139919337914992",
            "type": "expression_statement",
            "start": Point(row=25, column=8),
            "end": Point(row=25, column=19),
            "is_branch": False,
            "text": "$b = $temp;",
        },
        [("139919337913488", "")],
    ),
    (
        {
            "id": "139919337915376",
            "type": "for_statement",
            "start": Point(row=10, column=4),
            "end": Point(row=26, column=5),
            "is_branch": True,
            "text": "for (for($i = 2;$i <= $n;$i++)",
        },
        [("139919337914992", "")],
    ),
    (
        {
            "id": "139919337915376",
            "type": "for_statement",
            "start": Point(row=10, column=4),
            "end": Point(row=26, column=5),
            "is_branch": True,
            "text": "for (for($i = 2;$i <= $n;$i++)",
        },
        [("139919337904368", "")],
    ),
    (
        {
            "id": "139919337916336",
            "type": "return_statement",
            "start": Point(row=28, column=4),
            "end": Point(row=28, column=14),
            "is_branch": False,
            "text": "return $b;",
        },
        [("139919337915376", "False"), ("139919337909360", "")],
    ),
]
