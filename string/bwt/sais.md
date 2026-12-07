# SA-IS Algorithm
  

Today, I would like to write about my understanding of the SA-IS algorithm for constructing a suffix array. The algorithm was introduced by Ge Nong, Sen Zhang, and Wai Hong Chan in their 2009 paper, [_Linear Suffix Array Construction by Almost Pure Induced-Sorting_](https://doi.org/10.1109/DCC.2009.12).

# What is a suffix array?

Consider the string “banana”, this string has 6 suffixes.

|suffix|index|
|---|---|
|banana|0|
|anana|1|
|nana|2|
|ana|3|
|na|4|
|a|5|

And if we sort them, we have these:

|suffix|index|
|---|---|
|a|5|
|ana|3|
|anana|1|
|banana|0|
|na|4|
|nana|2|

And therefore the suffix array is `[5,3,1,0,4,2]`.

The suffix array can be used for many applications, for example, in text searching and compression. In this blog post, we are not going to dive deep into these application areas, and focus on the construction algorithm instead.

# A first look at the problem

At a first glance, sorting a bunch of strings is easy. We can simply create all the suffixes and then just sort it. The time required will be because the sorting performs comparison and each comparison takes time. Can we do any better? After all, the suffix array’s size is only .

Indeed we can. The SA-IS algorithm can construct the suffix array in time, and therefore it is asympotically optimal.

# Observation

Note that the costly operation above is the repeated string comparison, can we reduce the cost there? Indeed, most suffix array construction algorithms focus on that. While string comparison is costly, most of the string comparison operations are overlapping. For example, if we decides the suffixes pair:

Then we also have

Can we somehow leverage this? As we will see, the SA-IS is leveraging this idea again and again.

# The S type and L type suffixes

To start with, we introduce the ‘$’ character that is lexicographically smaller than any other alphabets, and append it to the end of the string. This is just to make it easier to start our induction.

Then we introduce the concept of ‘S’ type and ‘L’ type suffix as follow:

- The ‘$’ is a S type suffix by definition.
- If a suffix is lexicographically smaller than its immediately right hand side suffix, then it is a S type suffix.
- Otherwise it is a L type suffix.

> Intuitively, the S stands for smaller, and L stands for larger. We will soon see this is a bit misleading …

Following our banana example, the suffix types are as follow:

```txt
banana$
LSLSLLS
```

Computing the type is fairly easy. The key idea is to compute it from the right. The ‘$’ sign is always type ‘S’. How about the others? Determining that ‘a$’ is L type is trivial, all we need to do is to check that ‘a’ > ‘$’. In fact, in ‘banana’, all characters can be checked this way.

The only tricky part is if the initial characters are the same, then we cannot just compare one character.

In this case, we claim that the type is simply the type of the one on its right hand side. Here is an example.

```txt
paab$
 ?SLS
```

To determine the type of `aab$`, we claim that since ‘a’ = ‘a’, therefore, the type of `aab$` is simply the same as the type of `ab$`, which is S.

If we think about it, this is exactly leveraging our observation that string comparisons are overlapping. The string comparison is simply comparing the first letter and then compare the rest, but the rest is already computed, so we just use what we already have!

The implementation starts by replacing the input alphabet with positive integers and appending `0` as the unique sentinel:

```python
def suffix_array(text, *, trace=False, verify=False):
    alphabet = {
        ch: rank + 1
        for rank, ch in enumerate(sorted(set(text)))
    }
    encoded = [alphabet[ch] for ch in text] + [0]

    sa = _sais(
        encoded,
        alphabet_size=len(alphabet) + 1,
        trace=trace,
        verify=verify,
        verify_limit=100,
        depth=0,
    )

    return sa[1:]  # Remove the sentinel-only suffix.
```

SA-IS only needs an ordered integer alphabet; it does not need to know whether the original symbols were characters, bytes, or something else. Reserving `0` for the sentinel makes `$` smaller than every real symbol.

The S/L classification then translates almost directly from the definition:

```python
is_s = [False] * n
is_s[-1] = True

for i in range(n - 2, -1, -1):
    is_s[i] = s[i] < s[i + 1] or (
        s[i] == s[i + 1] and is_s[i + 1]
    )

def is_lms(i):
    return i > 0 and is_s[i] and not is_s[i - 1]
```

The equality case is exactly the overlapping-comparison idea above: when the first symbols are equal, the comparison has already been computed one position to the right.

# Why bother with L and S?

If we look at the suffix array with the L and S attached, we will find something interesting.

|suffix|index|type|
|---|---|---|
|$|6|S|
|a|5|L|
|ana|3|S|
|anana|1|S|
|banana|0|L|
|na|4|L|
|nana|2|L|

It isn’t very obvious with this short string. With a longer string, we will find that the ‘S’ type and ‘L’ type seems to cluster very well. This is because of this property:

In a suffix array, for all suffixes starting with the same character, all L suffixes goes before all S suffixes.

This property can be easily argued from the type assignment algorithm above. All L type suffixes must start with a character, either encounter the same character, or something smaller than it. The same goes with the S type (except the ‘$’). Symbolically, the L type must be `cccb` while the S type must be `cccd`. That is why all the L type suffixes are always smaller than the S type suffixes if they start with the same character.

> Recall S stands for smaller, but in fact, for the same character, S is actually larger, counterinituitive!

This classification immediately lead us to a fairly fast algorithm for a partial sorting. Just do a bucket sort on the first character and its type. Of course, we haven’t sorted the bucket yet, and we will deal with that later.

|initial character|L type|S type|
|---|---|---|
|$||$|
|a|a$||
|a||anana$,ana$|
|b|banana$||
|n|nana$,na$||

Although we display that as a table, in code we will simply represent it as an array together with an auxillary array that tell us where the bucket starts and ends.

L suffixes are inserted from the head of a bucket, while S suffixes are inserted from its tail:

```python
def bucket_heads():
    heads = [0] * alphabet_size
    total = 0
    for symbol, count in enumerate(counts):
        heads[symbol] = total
        total += count
    return heads

def bucket_tails():
    tails = [0] * alphabet_size
    total = 0
    for symbol, count in enumerate(counts):
        total += count
        tails[symbol] = total - 1
    return tails
```

These functions return fresh arrays because the insertion pointers move during each pass.

# Sorting the L type suffixes given the S types are sorted

Suppose we have the S type suffixes sorted (i.e. they are placed in the right positions in the suffix array), we can easily get the fully sorted suffix array using this surprising algorithm.

```txt
Scan the array from left to right
If the current suffix is not the full string
  If the suffix to the left of that suffix is L type
    Insert that into the end of the corresponding L type bucket
```

This is a bit abstract, so we will trace an example:

Step 1: Here are the initial buckets, note that the S types are already sorted and the L types buckets are emptied. The parenthesis represents the empty buckets, the suffixes outside the parenthesis are still in the array but is not part of the bucket.

|initial character|L type|S type|
|---|---|---|
|$||$|
|a|a$()||
|a||anana$,ana$|
|b|banana$()||
|n|nana$,na$()||

Step 2: The first one we find is ‘$’. The left suffix is ‘a$’, it is L type, so we put it into the right bucket.

|initial character|L type|S type|
|---|---|---|
|$||$|
|a|(a$)||
|a||ana$,anana$|
|b|banana$()||
|n|nana$,na$()||

Step 3: The next one we find is ‘a$’. The left suffix is ’na$’, it is L type, so we put it into the right bucket.

|initial character|L type|S type|
|---|---|---|
|$||$|
|a|(a$)||
|a||ana$,anana$|
|b|banana$()||
|n|nana$,(na$)||

Step 4: The next one we find is ‘ana$’. The left suffix is ’nana$’, it is L type, so we put it into the right bucket.

|initial character|L type|S type|
|---|---|---|
|$||$|
|a|(a$)||
|a||ana$,anana$|
|b|banana$()||
|n|(na$,nana$)||

…

and so on, eventually, we will get the fully sorted suffix array.

The algorithm works for this example, and it will generally work for any cases, but it is unclear why this algorithm works. The name of this algorithm is called inductive sort, and it’s name might give us a clue on how does it work.

Focusing on just the L bucket starting with `n`. We inserted `na$` in step 3 before `nana$` in step 4, and that is right order of insertion. The reason why we insert `na$` before `nana$` is because we saw `ana$` before `anana$`. This is why this algorithm is called inductive sort. The relative order to the L suffixes are induced by the relative order of the S suffixes.

The above is meant to give an intuitive idea, but it is not rigorous. You might wonder, what if we are talking about the full string, so that there is nothing on its right, or we are thinking about the right hand side of the L suffix is also an L suffix? To really convince us that the algorithm works, we need a proof, and we will prove this by induction.

1. The statement we wanted to prove is after the algorithm scanned a certain position, all positions on or to the left of it has the correct elements in it.
    
2. In the very first step, it is true because we will find ‘$’, and ‘$’ is obviously in the right position.
    
3. Now suppose the first `k-1` steps are good, considering the `k` step, and suppose we encounter a wrong suffix in the position.
    
4. Let the wrong suffix be , and the correct one is . These are both L suffixes because the algorithm only move L suffixes within its own bucket.
    
5. and cannot be empty string because a L suffix must have at least 2 characters long.
    
6. We have < and also > , >
    
7. Since the correct suffix is , we must have seen earlier, so we must have inserted already.
    
8. But we see before we see , so it must be the case that we have also seen earlier then .
    
9. So both and were seen, but in the wrong order. That is a contradiction because we assumed that order we seen earlier was correct.
    

# Relaxing the assumptions

Can we sort fewer S suffixes and still get the L suffixes correct?

Looking at the proof, we can see how we could relax the assumption. We note that the proof does not use the fact that the S suffixes are sorted in a really cruical way. Here is a revised version of it, attempting to prove less with less given condition.

1. The statement we wanted to prove is after the algorithm scanned a certain position, all **L** positions on or to the left of it has the correct elements in it.
    
2. In the very first step, it is true because we will find ‘$’, and it does not matter because we only cared about **L** positions.
    
3. Now suppose the first `k-1` steps are good, considering the `k` step, and suppose we encounter a wrong suffix in the position.
    
4. Let the wrong suffix be , and the correct one is . These are both L suffixes because the algorithm only move L suffixes within its own bucket.
    
5. and cannot be empty string because a L suffix must have at least 2 characters long.
    
6. We have < and also > , >
    
7. Since the correct suffix is , we must have seen earlier, so we must have inserted already.
    
8. But we see before we see , so it must be the case that we have also seen earlier then .
    
9. So both and were seen, but in the wrong order.
    

In order to proceed with step 9, if it happens that both and are type L, we can still use the induction hypothesis. If exactly one of and are type S, then we can still argue that the original order should not mess up the relative ordering of L type and S type. The last case, that both and are type S, is the true problem. We do need to make sure they were ordered properly before the algorithm starts.

It is just too good to be true if we can assume nothing and get the L type suffix sorted, turn out we still must sort some S type suffixes, but not all of them. It matters only if they can be or above. This type of S suffixes has a special property that they are the immediate right hand side of a L type suffix. In other words, they are the left most S type suffixes, or LMS for short.

Suppose we can get the LMS suffixes sorted, then we can use the inductive sort to get the L type suffixes sorted. Now the problem how about the S type suffixes?

# Sorting the S type suffixes as well

Intuition tells us L and S are symmetric, can we run the inductive sort in reverse and sort the S type suffixes given the L type suffixes. Yes we can.

```txt
Scan the array from right to left
If the current suffix is not the full string
  If the suffix to the left that suffix is S type
    Insert that into the beginning of the corresponding bucket
```

And the proof is similar.

1. The statement we wanted to prove is after the algorithm scanned a certain position, all positions on or to the right of it has the correct elements in it.
    
2. In the very first step, it is true because we will find the bucket with the largest character, and that string has to be of L type, which we assumed to be correct.
    
3. Now suppose the first `k-1` steps are good, considering the `k` step, and suppose we encounter a wrong suffix in the position.
    
4. Let the wrong suffix be , and the correct one is . These are both S suffixes because the algorithm only move S suffixes within its own bucket.
    
5. Beside the obviously correct ‘$’, all S suffixes have length at least 3, so and cannot be empty string.
    
6. We have < and also < , <
    
7. Since the correct suffix is , we must have seen earlier, so we must have inserted already.
    
8. But we see before we see , so it must be the case that we have also seen earlier then .
    
9. So both and were seen, but in the wrong order. That is a contradiction because we assumed that order we seen earlier was correct.
    

See, this is completely symmetric.

The implementation packages the forward and backward passes into one function:

```python
def induced_sort(lms_order):
    sa = [-1] * n

    tails = bucket_tails()
    for pos in reversed(lms_order):
        symbol = s[pos]
        sa[tails[symbol]] = pos
        tails[symbol] -= 1

    heads = bucket_heads()
    for slot in range(n):
        pos = sa[slot]
        if pos > 0 and not is_s[pos - 1]:
            predecessor = pos - 1
            symbol = s[predecessor]
            sa[heads[symbol]] = predecessor
            heads[symbol] += 1

    tails = bucket_tails()
    for slot in range(n - 1, -1, -1):
        pos = sa[slot]
        if pos > 0 and is_s[pos - 1]:
            predecessor = pos - 1
            symbol = s[predecessor]
            sa[tails[symbol]] = predecessor
            tails[symbol] -= 1

    return sa
```

There are two calls to this function. The first starts with the LMS positions in text order and sorts the LMS substrings for naming. The final call starts with the LMS suffixes in their true sorted order and induces the complete suffix array.

# Sorting the LMS suffixes

The problem of producing the suffix array is now reduced to sorting the LMS suffixes. We have a good news, because a LMS suffix must have a L right next to a S, at most half of the suffixes can be LMS.

Suppose we can recursively solve the problem of sorting the LMS suffixes, then we are done. Because .

The only problem is that sorting the LMS suffixes is not the same problem as creating a suffix array, so it is unclear how we would recursively solve a different problem. Unless we turn it into one. Looking at our banana again:

```txt
banana$
LSLSLLS
```

The LMS suffixes are

```txt
anana$
ana$
$
```

Wouldn’t it be cool if we could rename the substrings into an alphabet this way:

```txt
pq$
q$
$
```

And therefore, what we are really solving is the suffix array problem for the string `pq$`.

For `banana$`, the LMS substrings are `ana`, `ana$`, and `$`. To do the recursion trick, we need to assign integer names that preserve their lexicographic order. But how exactly do we find this renaming scheme?

# Renaming the strings

The strings to be renamed have a very special property. Each starts at an LMS character and ends **at the next LMS character, including that final character**. We will call these strings LMS substrings. Finding the set of all LMS substrings is not difficult, but what should we rename them to?

The naive approach is to map each LMS substring to a different name, but it won’t work since we basically forgot the original problem and solved the trivial problem of finding the suffix array of `123456$` with all distinct names. That won’t solve our problem.

This tell us the renaming must respect the original problem. In particular, it must be mapped to alphabets where it respect the comparison of the LMS substrings.

If we could sort the LMS substrings and do the obvious renaming, then we can build the new string for the recursive call!

The exact comparison is:

```python
def same_lms_substring(a, b):
    offset = 0

    while True:
        a_pos = a + offset
        b_pos = b + offset

        if s[a_pos] != s[b_pos] or is_s[a_pos] != is_s[b_pos]:
            return False

        if offset > 0:
            a_at_end = is_lms(a_pos)
            b_at_end = is_lms(b_pos)

            if a_at_end or b_at_end:
                return a_at_end and b_at_end

        offset += 1
```

We compare both the symbol and its S/L type until reaching the next LMS position on both sides. Including the ending LMS character is important: it makes the boundary part of the comparison.

# Sorting the LMS substrings

Now we are back to square 1. If we were to sort the LMS substrings, we are still going to have time, we could have at most LMS substrings!

Finally we are getting to the crux of the SA-IS paper. The author used the induction sort again for this purpose!

To start with, we put all the LMS suffixes into their corresponding S buckets. Sort the L suffixes Sort the S suffixes

And the claim is that this will sort the LMS substrings. This is just amazing. How exactly does that work?

# LMS Prefix

Instead of thinking about sorting the suffixes, we can also think of the problem as sorting the LMS prefixes. Earlier, when we were thinking about sorting the suffix array. The suffix array content is an integer that give us the index of where the suffix start, and the suffix always ends at the end of the string. Instead of that, we can think of that string ends at the next earliest LMS character. We call these strings the LMS prefixes.

Note that LMS prefixes are different from LMS substrings. LMS prefixes are required to end at the LMS character, but it can start anywhere on or after the previous LMS character. So we can still have L type LMS prefix or S type LMS prefix depending on the first character.

On the other hand, an LMS substring must start from an LMS character and include the next LMS character.

The set of LMS suffixes are all the type S LMS prefixes of length 1.

Now we wanted to prove, in the L pass, we will sort all the L type LMS prefixes. Bring back our good old proof:

1. The statement we wanted to prove is after the algorithm scanned a certain position, all **L** positions on or to the left of it has the correct elements in it.
    
2. In the very first step, it is true because we will find ‘$’, and ‘$’ is obviously in the right position.
    
3. Now suppose the first `k-1` steps are good, considering the `k` step, and suppose we encounter a wrong suffix in the position.
    
4. Let the wrong prefix be , and the correct one is . These are both L prefixes because the algorithm only move L prefixes within its own bucket.
    
5. The L type LMS prefix must have at least length 2, so and cannot be empty string.
    
6. We have < and also > , >
    
7. Since the correct prefix is , we must have seen earlier, so we must have inserted already.
    
8. But we see before we see , so it must be the case that we have also seen earlier then .
    
9. So both and were seen, but in the wrong order.
    

If both and are L type prefixes, this contradicts with the inductive hypothesis. If exactly one of or is S type prefix, then we argue just by moving the L type prefix cannot mess up the relative ordering between S type and L type. If both and are S type prefixes, then being a S type prefix that is a suffix, it can only be length 1. (Otherwise it wouldn’t be LMS prefix anymore).

In the backward pass,

1. The statement we wanted to prove is after the algorithm scanned a certain position, all positions on or to the right of it has the correct elements in it.
    
2. In the very first step, we will find a L prefix and that is correct already.
    
3. Now suppose the first `k-1` steps are good, considering the `k` step, and suppose we encounter a wrong suffix in the position.
    
4. Let the wrong prefix be , and the correct one is . These are both S prefixes because the algorithm only move S prefixes within its own bucket.
    
5. Step 5 is tricky here.
    
6. We have < and also < , <
    
7. Since the correct prefix is , we must have seen earlier, so we must have inserted already.
    
8. But we see before we see , so it must be the case that we have also seen earlier then .
    
9. So both and were seen, but in the wrong order. That is a contradiction because we assumed that order we seen earlier was correct.
    

Step 5 is getting in our way, in general, we cannot claim or are not empty string, and that is not great for the proof, so I relaxed the goal of the proof. I would like to show that all length > 1 LMS prefixes are sorted. Now step 5 is obvious, if it is length 1 so that or are empty strings, we don’t care that case.

# LMS Substrings again

Now we have the LMS prefixes sorted except the length 1 ones. The induced order lets us extract the LMS positions in sorted order. A linear scan of this list can then determine the names of the LMS substrings.

First, retain only LMS positions from the result of the initial induced sort:

```python
first_sa = induced_sort(lms_positions)
sorted_lms = [pos for pos in first_sa if is_lms(pos)]
```

Then assign the same integer to equal adjacent LMS substrings and increment it whenever the substring changes:

```python
name_at_position = [-1] * n
name = -1
previous = -1

for pos in sorted_lms:
    if previous == -1 or not same_lms_substring(previous, pos):
        name += 1
    name_at_position[pos] = name
    previous = pos

reduced = [name_at_position[pos] for pos in lms_positions]
```

There are two orders here that are easy to mix up:

- `sorted_lms` is lexicographic order. We use it to assign names.
- `lms_positions` is text order. We use it to construct the reduced string.

The reduced string must describe the original text from left to right. Its suffix array will tell us the lexicographic order of the original LMS suffixes.

If every LMS substring has a distinct name, those names are already ranks and can be inverted directly:

```python
if number_of_names == len(lms_positions):
    ordered_lms = [0] * len(lms_positions)

    for text_order_index, name in enumerate(reduced):
        ordered_lms[name] = lms_positions[text_order_index]
```

Otherwise, recursively construct the suffix array of the reduced string:

```python
else:
    reduced_sa = _sais(reduced, number_of_names, ...)
    ordered_lms = [
        lms_positions[index]
        for index in reduced_sa
    ]
```

The reduced string ends in the sentinel’s name, `0`, so it satisfies the same input contract as the original encoded string. It contains at most half as many symbols, giving

One final induced sort from `ordered_lms` produces the complete suffix array.

This concludes the theory of the SA-IS algorithm.

# Tracing the algorithm

The command-line program traces by default, displaying each array vertically with one row per position so that the output has the same shape as the tables in this post. Pass `--no-trace` when only the final suffix array is needed.

1. The encoded string and its S, L, and LMS classifications.
2. The suffix array after LMS placement.
3. The suffix array after L induction.
4. The suffix array after S induction.
5. The sorted LMS positions, assigned names, and reduced string.
6. Any recursive call and the recovered LMS order.
7. The three stages of the final induced sort.

For example:

```console
$ python sais.py banana --verify

SA-IS call at recursion depth 0

Classify suffixes
| position | symbol | type |
|----------|--------|------|
| 0        | 2      | L    |
| 1        | 1      | LMS  |
| 2        | 3      | L    |
| 3        | 1      | LMS  |
| 4        | 3      | L    |
| 5        | 1      | L    |
| 6        | 0      | LMS  |

...

Suffix array: [5, 3, 1, 0, 4, 2]
   5: a
   3: ana
   1: anana
   0: banana
   4: na
   2: nana
```

The `--verify` option compares the result with direct suffix sorting for small inputs. That direct method is slow, so it is a useful correctness check during development rather than part of SA-IS itself.

# Complete implementation

The fragments above are shown beside the ideas they implement. Here is the complete runnable program in one place:

- [Download `sais.py`](https://cshung.github.io/sais.py)
- Run `python sais.py banana --verify` to see every induced-sorting pass.
- Run `python sais.py banana --no-trace` for just the suffix array.

```python
"""A traceable implementation of the SA-IS suffix-array algorithm."""

from __future__ import annotations

import argparse
from collections.abc import Sequence


def suffix_array(
    text: str,
    *,
    trace: bool = False,
    verify: bool = False,
    verify_limit: int = 100,
) -> list[int]:
    """Return the starting positions of text's suffixes in sorted order."""
    alphabet = {ch: rank + 1 for rank, ch in enumerate(sorted(set(text)))}
    encoded = [alphabet[ch] for ch in text] + [0]

    sa = _sais(
        encoded,
        alphabet_size=len(alphabet) + 1,
        trace=trace,
        verify=verify,
        verify_limit=verify_limit,
        depth=0,
    )

    # The sentinel-only suffix is always first and is not part of text.
    assert sa[0] == len(text)
    return sa[1:]


def _sais(
    s: list[int],
    alphabet_size: int,
    *,
    trace: bool,
    verify: bool,
    verify_limit: int,
    depth: int,
) -> list[int]:
    n = len(s)
    indent = "  " * depth

    assert n >= 1
    assert s[-1] == 0
    assert s.count(0) == 1
    assert all(0 < symbol < alphabet_size for symbol in s[:-1])

    def trace_line(text: str) -> None:
        if not trace:
            return

        print(f"\n{indent}{text}")

    def show_table(
        title: str,
        *columns: tuple[str, Sequence[object]],
    ) -> None:
        if not trace:
            return

        lengths = {len(values) for _, values in columns}
        assert len(lengths) == 1

        text_columns = [
            (heading, [str(value) for value in values])
            for heading, values in columns
        ]
        widths = [
            max(len(heading), *(len(value) for value in values))
            for heading, values in text_columns
        ]

        print(f"\n{indent}{title}")
        print(
            f"{indent}| "
            + " | ".join(
                f"{heading:<{width}}"
                for (heading, _), width in zip(text_columns, widths)
            )
            + " |"
        )
        print(
            f"{indent}|-"
            + "-|-".join("-" * width for width in widths)
            + "-|"
        )

        row_count = lengths.pop()
        for row_index in range(row_count):
            print(
                f"{indent}| "
                + " | ".join(
                    f"{values[row_index]:<{width}}"
                    for (_, values), width in zip(text_columns, widths)
                )
                + " |"
            )

    def show_sa(title: str, sa: Sequence[int]) -> None:
        suffixes = [
            "·" if pos == -1 else "".join(map(str, s[pos:]))
            for pos in sa
        ]
        show_table(
            title,
            ("slot", list(range(n))),
            ("suffix start", ["·" if pos == -1 else pos for pos in sa]),
            ("suffix", suffixes),
        )

    if n == 1:
        show_sa("Base case", [0])
        return [0]

    # S-type means this suffix is smaller than the suffix immediately after it.
    is_s = [False] * n
    is_s[-1] = True

    for i in range(n - 2, -1, -1):
        is_s[i] = s[i] < s[i + 1] or (
            s[i] == s[i + 1] and is_s[i + 1]
        )

    def is_lms(i: int) -> bool:
        return i > 0 and is_s[i] and not is_s[i - 1]

    lms_positions = [i for i in range(1, n) if is_lms(i)]
    types = ["LMS" if is_lms(i) else "S" if is_s[i] else "L" for i in range(n)]

    trace_line(f"SA-IS call at recursion depth {depth}")
    show_table(
        "Classify suffixes",
        ("position", list(range(n))),
        ("symbol", s),
        ("type", types),
    )

    counts = [0] * alphabet_size
    for symbol in s:
        counts[symbol] += 1

    def bucket_heads() -> list[int]:
        heads = [0] * alphabet_size
        total = 0
        for symbol, count in enumerate(counts):
            heads[symbol] = total
            total += count
        return heads

    def bucket_tails() -> list[int]:
        tails = [0] * alphabet_size
        total = 0
        for symbol, count in enumerate(counts):
            total += count
            tails[symbol] = total - 1
        return tails

    def induced_sort(lms_order: Sequence[int], phase: str) -> list[int]:
        sa = [-1] * n

        # LMS suffixes are S-type, so seed them at their bucket tails.
        tails = bucket_tails()
        for pos in reversed(lms_order):
            symbol = s[pos]
            sa[tails[symbol]] = pos
            tails[symbol] -= 1
        show_sa(f"{phase}: place LMS suffixes", sa)

        # Scanning left-to-right discovers L-type predecessors in sorted order.
        heads = bucket_heads()
        for slot in range(n):
            pos = sa[slot]
            if pos <= 0:
                continue

            predecessor = pos - 1
            if not is_s[predecessor]:
                symbol = s[predecessor]
                sa[heads[symbol]] = predecessor
                heads[symbol] += 1
        show_sa(f"{phase}: induce L suffixes", sa)

        # The symmetric right-to-left pass discovers S-type predecessors.
        tails = bucket_tails()
        for slot in range(n - 1, -1, -1):
            pos = sa[slot]
            if pos <= 0:
                continue

            predecessor = pos - 1
            if is_s[predecessor]:
                symbol = s[predecessor]
                sa[tails[symbol]] = predecessor
                tails[symbol] -= 1
        show_sa(f"{phase}: induce S suffixes", sa)

        return sa

    first_sa = induced_sort(lms_positions, "First induced sort")
    sorted_lms = [pos for pos in first_sa if is_lms(pos)]

    def same_lms_substring(a: int, b: int) -> bool:
        """Compare through, and including, the next LMS position."""
        offset = 0

        while True:
            a_pos = a + offset
            b_pos = b + offset

            if s[a_pos] != s[b_pos] or is_s[a_pos] != is_s[b_pos]:
                return False

            if offset > 0:
                a_at_end = is_lms(a_pos)
                b_at_end = is_lms(b_pos)

                if a_at_end or b_at_end:
                    return a_at_end and b_at_end

            offset += 1

    # Equal adjacent LMS substrings receive the same integer name.
    name_at_position = [-1] * n
    name = -1
    previous = -1

    for pos in sorted_lms:
        if previous == -1 or not same_lms_substring(previous, pos):
            name += 1
        name_at_position[pos] = name
        previous = pos

    # Reading names in text order creates the smaller recursive string.
    reduced = [name_at_position[pos] for pos in lms_positions]
    number_of_names = name + 1

    show_table(
        "Name LMS substrings in sorted order",
        ("rank", list(range(len(sorted_lms)))),
        ("LMS position", sorted_lms),
        ("name", [name_at_position[pos] for pos in sorted_lms]),
    )
    show_table(
        "Build the reduced string in text order",
        ("text index", list(range(len(lms_positions)))),
        ("LMS position", lms_positions),
        ("name", reduced),
    )

    if number_of_names == len(lms_positions):
        # Distinct names are already ranks, so inversion gives sorted LMS order.
        ordered_lms = [0] * len(lms_positions)
        for text_order_index, lms_name in enumerate(reduced):
            ordered_lms[lms_name] = lms_positions[text_order_index]
        show_table(
            "All LMS names are distinct",
            ("rank", list(range(len(ordered_lms)))),
            ("LMS position", ordered_lms),
        )
    else:
        reduced_sa = _sais(
            reduced,
            alphabet_size=number_of_names,
            trace=trace,
            verify=verify,
            verify_limit=verify_limit,
            depth=depth + 1,
        )
        ordered_lms = [lms_positions[index] for index in reduced_sa]
        show_table(
            "Recover LMS order from recursive suffix array",
            ("rank", list(range(len(ordered_lms)))),
            ("reduced suffix", reduced_sa),
            ("LMS position", ordered_lms),
        )

    final_sa = induced_sort(ordered_lms, "Final induced sort")

    if verify and n <= verify_limit:
        expected = sorted(range(n), key=lambda pos: s[pos:])
        assert final_sa == expected, (
            f"SA-IS result differs from direct sorting:\n"
            f"actual:   {final_sa}\n"
            f"expected: {expected}"
        )

    return final_sa


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="?", default="banana")
    parser.add_argument(
        "--trace",
        action=argparse.BooleanOptionalAction,
        default=True,
    )
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()

    sa = suffix_array(args.text, trace=args.trace, verify=args.verify)
    print(f"\nSuffix array: {sa}")
    for pos in sa:
        print(f"{pos:>4}: {args.text[pos:]}")


if __name__ == "__main__":
    main()
```

# Reference

Ge Nong, Sen Zhang, and Wai Hong Chan, [_Linear Suffix Array Construction by Almost Pure Induced-Sorting_](https://doi.org/10.1109/DCC.2009.12), Data Compression Conference, 2009, pp. 193–202.