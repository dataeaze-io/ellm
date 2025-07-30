use std::collections::HashMap;
use std::time::Instant;
use std::fs::read_to_string;

#[derive(Default)]
struct TrieNode {
    children: HashMap<char, TrieNode>,
    is_end: bool,
}

impl TrieNode {
    fn new() -> TrieNode {
        TrieNode {
            children: HashMap::new(),
            is_end: false,
        }
    }
}

struct Trie {
    root: TrieNode,
}

impl Trie {
    fn new() -> Trie {
        Trie { root: TrieNode::new() }
    }


    fn insert(&mut self, word: &str) {
        let mut node = &mut self.root;
        for c in word.chars() {
            node = node.children.entry(c).or_insert(TrieNode::new());
        }
        node.is_end = true;
    }

    fn search(&self, prefix: &str) -> Vec<String> {
        let mut node = &self.root;
        for c in prefix.chars() {
            if let Some(next_node) = node.children.get(&c) {
                node = next_node;
            } else {
                return vec![];
            }
        }
        let mut res: Vec<String> = Vec::new();
        self.dfs(node, &mut prefix.to_string(), &mut res);
        res
    }

    fn dfs(&self, node: &TrieNode, path: &mut String, res: &mut Vec<String>) {
        if node.is_end {
            res.push(path.clone());
        }
        for (c, next_node) in &node.children {
            path.push(*c);
            self.dfs(next_node, path, res);
            path.pop();
        }
    }
}

fn read_lines(filename: &str) -> Vec<String> {
    read_to_string(filename)
            .unwrap()
            .lines()
            .map(String::from)
            .collect()
}

fn main() {
   
   
    let mut trie = Trie::new();
    // trie.insert("suggest");
    // trie.insert("suggestion");
    // trie.insert("sugar");
    // trie.insert("super");
    
    for words in read_lines("data/english.txt") {
        trie.insert(&words);
    }

    let now = Instant::now();
    let suggestions = trie.search("aug");
    let elapsed = now.elapsed();
    println!("{:?}", suggestions);

    println!("Time taken: {:?}", elapsed);


}
