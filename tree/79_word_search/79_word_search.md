Medium

Given an `m x n` grid of characters `board` and a string `word`, return `true` _if_ `word` _exists in the grid_.

The word can be constructed from letters of sequentially adjacent cells, where adjacent cells are horizontally or vertically neighboring. The same letter cell may not be used more than once.

**Example 1:**

![](./79_word_search_images/14cba666a861265bc9319e6012e49f78_MD5.jpg)

**Input:** board = [["A","B","C","E"],["S","F","C","S"],["A","D","E","E"]], word = "ABCCED"
**Output:** true

**Example 2:**

![](./79_word_search_images/053c96aa203f8cbe75bd4fba93da1768_MD5.jpg)

**Input:** board = [["A","B","C","E"],["S","F","C","S"],["A","D","E","E"]], word = "SEE"
**Output:** true

**Example 3:**

![](./79_word_search_images/23498043866cfc2174c9ea3c5357f45b_MD5.jpg)

**Input:** board = [["A","B","C","E"],["S","F","C","S"],["A","D","E","E"]], word = "ABCB"
**Output:** false

**Constraints:**

- `m == board.length`
- `n = board[i].length`
- `1 <= m, n <= 6`
- `1 <= word.length <= 15`
- `board` and `word` consists of only lowercase and uppercase English letters.

**Follow up:** Could you use search pruning to make your solution faster with a larger `board`?

[[79_word_search_images/3986a3fc71803cf7e50f335149fb9571_MD5.jpg|Open: Pasted image 20261218150219.png]]
![[79_word_search_images/3986a3fc71803cf7e50f335149fb9571_MD5.jpg]]