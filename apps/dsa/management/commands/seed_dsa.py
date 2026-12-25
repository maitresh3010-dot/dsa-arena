from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.dsa.models import Problem, Topic

TOPICS_DATA = [
    {
        'title': 'Arrays',
        'slug': 'arrays',
        'description': 'Master traversal, two pointers, sliding window, prefix sums, and binary search on arrays.',
        'order_index': 1,
    },
    {
        'title': 'Strings',
        'slug': 'strings',
        'description': 'Build intuition for pattern matching, anagrams, palindromes, and rolling hash techniques.',
        'order_index': 2,
    },
    {
        'title': 'Linked Lists',
        'slug': 'linked-lists',
        'description': 'Practice pointer manipulation, cycle detection, reversal, and merging linked structures.',
        'order_index': 3,
    },
    {
        'title': 'Trees',
        'slug': 'trees',
        'description': 'Explore binary trees, BSTs, traversals, lowest common ancestor, and tree DP.',
        'order_index': 4,
    },
    {
        'title': 'Graphs',
        'slug': 'graphs',
        'description': 'Learn BFS, DFS, shortest paths, topological sort, union-find, and minimum spanning trees.',
        'order_index': 5,
    },
    {
        'title': 'Dynamic Programming',
        'slug': 'dynamic-programming',
        'description': 'Break down overlapping subproblems using memoization, tabulation, and state compression.',
        'order_index': 6,
    },
]

PROBLEMS_DATA = [
    # --- Arrays (4) ---
    {
        'topic_slug': 'arrays',
        'title': 'Largest Element in an Array',
        'sub_topic': 'Traversal',
        'difficulty': Problem.Difficulty.BASIC,
        'platform': Problem.Platform.GFG,
        'problem_url': 'https://www.geeksforgeeks.org/problems/largest-element-in-array4009/1',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'arrays',
        'title': 'Two Sum',
        'sub_topic': 'Hash Map',
        'difficulty': Problem.Difficulty.EASY,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/two-sum/',
        'is_battle_ready': True,
        'statement': (
            'Given an array of integers `nums` and an integer `target`, return the indices of the '
            'two numbers such that they add up to `target`.\n\n'
            'You may assume that each input has exactly one solution, and you may not use the same '
            'element twice.\n\n'
            'Input format: First line contains `n` and `target`. Second line contains `n` space-separated integers.\n'
            'Output format: Two space-separated 0-based indices `i j` with `i < j`.'
        ),
        'sample_cases': [
            {'input': '4 9\n2 7 11 15', 'output': '0 1'},
            {'input': '3 6\n3 2 4', 'output': '1 2'},
        ],
        'hidden_cases': [
            {'input': '2 6\n3 3', 'output': '0 1'},
            {'input': '5 -8\n-1 -2 -3 -4 -5', 'output': '2 4'},
            {'input': '6 10\n0 4 3 0 6 12', 'output': '1 4'},
        ],
    },
    {
        'topic_slug': 'arrays',
        'title': 'Maximum Subarray',
        'sub_topic': 'Kadane Algorithm',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/maximum-subarray/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'arrays',
        'title': 'Median of Two Sorted Arrays',
        'sub_topic': 'Binary Search',
        'difficulty': Problem.Difficulty.ADVANCED,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/median-of-two-sorted-arrays/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    # --- Strings (4) ---
    {
        'topic_slug': 'strings',
        'title': 'Reverse a String',
        'sub_topic': 'Two Pointers',
        'difficulty': Problem.Difficulty.BASIC,
        'platform': Problem.Platform.GFG,
        'problem_url': 'https://www.geeksforgeeks.org/problems/reverse-a-string/1',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'strings',
        'title': 'Valid Anagram',
        'sub_topic': 'Frequency Counting',
        'difficulty': Problem.Difficulty.EASY,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/valid-anagram/',
        'is_battle_ready': True,
        'statement': (
            'Given two lowercase strings `s` and `t`, return `true` if `t` is an anagram of `s`, '
            'and `false` otherwise.\n\n'
            'Input format: Two lines containing strings `s` and `t`.\n'
            'Output format: `true` or `false`.'
        ),
        'sample_cases': [
            {'input': 'anagram\nnagaram', 'output': 'true'},
            {'input': 'rat\ncar', 'output': 'false'},
        ],
        'hidden_cases': [
            {'input': 'listen\nsilent', 'output': 'true'},
            {'input': 'a\nab', 'output': 'false'},
            {'input': 'aacc\nccac', 'output': 'false'},
        ],
    },
    {
        'topic_slug': 'strings',
        'title': 'Longest Substring Without Repeating Characters',
        'sub_topic': 'Sliding Window',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/longest-substring-without-repeating-characters/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'strings',
        'title': 'Minimum Window Substring',
        'sub_topic': 'Sliding Window',
        'difficulty': Problem.Difficulty.HARD,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/minimum-window-substring/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    # --- Linked Lists (4) ---
    {
        'topic_slug': 'linked-lists',
        'title': 'Count Nodes of Linked List',
        'sub_topic': 'Traversal',
        'difficulty': Problem.Difficulty.BASIC,
        'platform': Problem.Platform.GFG,
        'problem_url': 'https://www.geeksforgeeks.org/problems/count-nodes-of-linked-list/1',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'linked-lists',
        'title': 'Reverse Linked List',
        'sub_topic': 'Pointer Reversal',
        'difficulty': Problem.Difficulty.EASY,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/reverse-linked-list/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'linked-lists',
        'title': 'Linked List Cycle II',
        'sub_topic': 'Fast & Slow Pointers',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/linked-list-cycle-ii/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'linked-lists',
        'title': 'Merge k Sorted Lists',
        'sub_topic': 'Heap / Divide & Conquer',
        'difficulty': Problem.Difficulty.HARD,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/merge-k-sorted-lists/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    # --- Trees (4) ---
    {
        'topic_slug': 'trees',
        'title': 'Preorder Traversal',
        'sub_topic': 'DFS Traversal',
        'difficulty': Problem.Difficulty.BASIC,
        'platform': Problem.Platform.GFG,
        'problem_url': 'https://www.geeksforgeeks.org/problems/preorder-traversal/1',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'trees',
        'title': 'Maximum Depth of Binary Tree',
        'sub_topic': 'Recursion',
        'difficulty': Problem.Difficulty.EASY,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/maximum-depth-of-binary-tree/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'trees',
        'title': 'Lowest Common Ancestor of a Binary Tree',
        'sub_topic': 'LCA',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-tree/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'trees',
        'title': 'Binary Tree Maximum Path Sum',
        'sub_topic': 'Tree DP',
        'difficulty': Problem.Difficulty.HARD,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/binary-tree-maximum-path-sum/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    # --- Graphs (4) ---
    {
        'topic_slug': 'graphs',
        'title': 'BFS of Graph',
        'sub_topic': 'BFS',
        'difficulty': Problem.Difficulty.EASY,
        'platform': Problem.Platform.GFG,
        'problem_url': 'https://www.geeksforgeeks.org/problems/bfs-traversal-of-graph/1',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'graphs',
        'title': 'Number of Islands',
        'sub_topic': 'Grid DFS / BFS',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/number-of-islands/',
        'is_battle_ready': True,
        'statement': (
            'Given an `m x n` 2D grid of `1`s (land) and `0`s (water), count the number of islands.\n\n'
            'An island is surrounded by water and is formed by connecting adjacent lands horizontally '
            'or vertically.\n\n'
            'Input format: First line contains `m` and `n`. Next `m` lines each contain `n` characters (`0` or `1`).\n'
            'Output format: Single integer representing the number of islands.'
        ),
        'sample_cases': [
            {'input': '4 5\n11110\n11010\n11000\n00000', 'output': '1'},
            {'input': '4 5\n11000\n11000\n00100\n00011', 'output': '3'},
        ],
        'hidden_cases': [
            {'input': '1 1\n0', 'output': '0'},
            {'input': '1 1\n1', 'output': '1'},
            {'input': '3 3\n101\n010\n101', 'output': '5'},
        ],
    },
    {
        'topic_slug': 'graphs',
        'title': 'Shortest Routes I',
        'sub_topic': 'Dijkstra Algorithm',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.CSES,
        'problem_url': 'https://cses.fi/problemset/task/1671',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'graphs',
        'title': 'Word Ladder',
        'sub_topic': 'Shortest Path BFS',
        'difficulty': Problem.Difficulty.HARD,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/word-ladder/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    # --- Dynamic Programming (4) ---
    {
        'topic_slug': 'dynamic-programming',
        'title': 'Climbing Stairs',
        'sub_topic': '1D DP',
        'difficulty': Problem.Difficulty.EASY,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/climbing-stairs/',
        'is_battle_ready': True,
        'statement': (
            'You are climbing a staircase. It takes `n` steps to reach the top.\n\n'
            'Each time you can either climb 1 or 2 steps. In how many distinct ways can you climb '
            'to the top?\n\n'
            'Input format: A single integer `n` (1 <= n <= 45).\n'
            'Output format: A single integer representing the number of distinct ways.'
        ),
        'sample_cases': [
            {'input': '2', 'output': '2'},
            {'input': '3', 'output': '3'},
        ],
        'hidden_cases': [
            {'input': '1', 'output': '1'},
            {'input': '5', 'output': '8'},
            {'input': '10', 'output': '89'},
        ],
    },
    {
        'topic_slug': 'dynamic-programming',
        'title': 'Coin Change',
        'sub_topic': 'Unbounded Knapsack',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.LEETCODE,
        'problem_url': 'https://leetcode.com/problems/coin-change/',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'dynamic-programming',
        'title': 'Grid Paths',
        'sub_topic': '2D DP',
        'difficulty': Problem.Difficulty.MEDIUM,
        'platform': Problem.Platform.CSES,
        'problem_url': 'https://cses.fi/problemset/task/1638',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
    {
        'topic_slug': 'dynamic-programming',
        'title': 'Frog Jump',
        'sub_topic': 'State DP',
        'difficulty': Problem.Difficulty.ADVANCED,
        'platform': Problem.Platform.CODEFORCES,
        'problem_url': 'https://codeforces.com/problemset',
        'is_battle_ready': False,
        'statement': '',
        'sample_cases': [],
        'hidden_cases': [],
    },
]


class Command(BaseCommand):
    help = 'Idempotently seed 6 DSA topics and 24 curated problems (4 battle-ready).'

    @transaction.atomic
    def handle(self, *args, **options):
        topic_map = {}
        topics_created = 0

        for data in TOPICS_DATA:
            topic, created = Topic.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'title': data['title'],
                    'description': data['description'],
                    'order_index': data['order_index'],
                },
            )
            topic_map[topic.slug] = topic
            if created:
                topics_created += 1

        problems_created = 0
        battle_ready_count = 0

        for data in PROBLEMS_DATA:
            topic = topic_map[data['topic_slug']]
            defaults = {k: v for k, v in data.items() if k not in ('topic_slug', 'title')}
            _, created = Problem.objects.update_or_create(
                topic=topic,
                title=data['title'],
                defaults=defaults,
            )
            if created:
                problems_created += 1
            if data['is_battle_ready']:
                battle_ready_count += 1

        try:
            cache.delete('dsa:topics:anon')
        except Exception:
            # Redis may not be running during offline seeding
            pass

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {len(TOPICS_DATA)} topics ({topics_created} new), '
                f'{len(PROBLEMS_DATA)} problems ({problems_created} new), '
                f'{battle_ready_count} battle-ready.'
            )
        )
