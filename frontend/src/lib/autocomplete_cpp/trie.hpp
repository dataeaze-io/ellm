#ifndef TRIE_HPP
#define TRIE_HPP

#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

class TrieNode {

  std::unordered_map<char, std::unique_ptr<TrieNode>> children;
  bool isEndOfWord;
  friend class Trie;

public:
  TrieNode() : isEndOfWord(false) {}
};

class Trie {
private:
  std::unique_ptr<TrieNode> root;

public:
  Trie() : root(std::make_unique<TrieNode>()) {}
  void insert(const std::string &word);
  bool search(const std::string &word);
  std::vector<std::string> suffixes(const std::string &prefix);
  void dfs(TrieNode *node, std::string currentPrefix, std::vector<std::string> &result);
};

#endif // TRIE_HPP