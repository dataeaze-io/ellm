#include "trie.hpp"
#include <iostream>
#include <string>
#include <fstream>
#include <vector>
#include <chrono>

using namespace std;
using namespace std::chrono;

void Trie::insert(const std::string &word) {
    TrieNode *current = root.get();
    if (!current) {
        cout << "Root is null" << endl;
        return;
    }
    for (char ch: word) {
        if (current->children.find(ch) == current->children.end()) {
            current->children[ch] = std::make_unique<TrieNode>();
        } else {
        }
        current = current->children[ch].get();
    }
    current->isEndOfWord = true;
}


bool Trie::search(const std::string &word) { 
    // Search for a word in the trie
    // Returns true if the word exists, false otherwise
    // Searches for whole word match only
    TrieNode *current = root.get();
    for (char ch: word) {
        if (current->children.find(ch) == current->children.end()) {
            return current->isEndOfWord; // If the character is not found, return false
        }
        current = current->children[ch].get();
    }
    return current->isEndOfWord;
}


void Trie::dfs(TrieNode *node, std::string currentPrefix, std::vector<std::string> &result) {
    if (node->isEndOfWord) {
        result.push_back(currentPrefix);
    }
    for (const auto &pair: node->children) {
        const char ch = pair.first;
        TrieNode *childNode = pair.second.get();
        dfs(childNode, currentPrefix + ch, result);
    }
}


std::vector<std::string> Trie::suffixes(const std::string &prefix) {
    std::vector<std::string> result;
    TrieNode *current = root.get();
    for (char ch: prefix) {
        if (current->children.find(ch) == current->children.end()) {
            return result; // Prefix not found
        }
        current = current->children[ch].get();
    }

    // If we reach here, the prefix exists in the trie
    // Perform DFS from the current node to find all suffixes
    dfs(current, prefix, result);
    return result;
}


std::vector<std::string> read_lines(ifstream &file) {
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(file, line)) {
        // cout << line << endl;
        lines.push_back(line);
    }
    return lines;
}

#if 0 
// int main(int argc, char *argv[]) {
//     Trie trie;
//     trie.insert("hello");
//     trie.insert("hell");
//     trie.insert("heaven");
//     trie.insert("heavy");

//     cout << "Searching for 'hello': " << (trie.search("hello") ? "Found" : "Not Found") << endl;
//     cout << "Searching for 'hell': " << (trie.search("hell") ? "Found" : "Not Found") << endl;
//     cout << "Searching for 'he': " << (trie.search("he") ? "Found" : "Not Found") << endl;
//     cout << "Searching for 'heavy': " << (trie.search("heavy") ? "Found" : "Not Found") << endl;

//     vector<string> suffixes = trie.suffixes("a");
//     cout << "Suffixes of 'a': ";
//     for (const string &suffix: suffixes) {
//         cout << suffix << " ";
//     }
//     cout << endl;

//     return 0;
// }
#endif

int main(int argc, char *argv[]) {
    
    if (argc < 2) {
        cerr << "Usage: " << argv[0] << " <word_list_file.txt>" << endl;
        return 1;
    }
    std::string inputfile = std::string(argv[1]);
    ifstream file(inputfile);
    if (!file.is_open()) {
        cerr << "Error opening file" << endl;
        return 1;
    }

    Trie trie;
    vector<string> lines = read_lines(file);
    for (const string &line: lines) {
        trie.insert(line);
    }

    auto start = high_resolution_clock::now();
    std::string prefix = "aug";
    std::vector<std::string> suffixes = trie.suffixes(prefix);
    auto end = high_resolution_clock::now();
    auto duration = duration_cast<microseconds>(end - start);
    cout << "Suffixes of '" << prefix << "': ";
    for (const string &suffix: suffixes) {
        cout << suffix << " ";
    }
    cout << endl;
    cout << "Time taken to find suffixes: " << duration.count() << " microseconds" << endl;
    cout << "Total number of words in the trie: " << lines.size() << endl;
    cout << "Total number of suffixes found: " << suffixes.size() << endl;
    

    return 0;
}