#!/usr/bin/env python3
import os, sys, urllib, requests, json, collections, functools, datetime, re
import pytest
from bs4 import BeautifulSoup


class Tags:
    
    def __init__(self, path_to_the_file, limit=1000):
        """
        Put here any fields that you think you will need.
        """
        if not os.path.isfile(path_to_the_file):
            raise FileNotFoundError(f"The file {path_to_the_file} does not exist")
        
        self.records = self._load_data(path_to_the_file, limit)
        self.tags_stats = collections.defaultdict(lambda: {'word_count': 0, 'char_count': 0, 'popularity': 0})
        self.movie_tags = collections.defaultdict(set)
        self._process_data()
    
    def _load_data(self, file_path, limit):
        """Load data from CSV file with header auto-detection and validation"""
        records = []
        line_count = 0
    
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
            
                first_line = f.readline().strip()
                line_count += 1
                parts = first_line.split(',')
            
                is_header = not parts[0].strip().isdigit()
                
            
                if not is_header and len(parts) >= 3:
                    records.append({
                        'userId': parts[0].strip(),
                        'movieId': parts[1].strip(),
                        'tag': parts[2].strip()
                    })
            
                for line in f:
                    line_count += 1
                    if len(records) >= limit:
                        break
                
                    line = line.strip()
                    if not line: 
                        continue
                
                    parts = line.split(',')
                    if len(parts) != 3:
                        print('TEST FAIL!!!!!!!!!!!!!!!!!!!!!!!!!!')
                        break
                    if len(parts) >= 3:
                        records.append({
                            'userId': parts[0].strip(),
                            'movieId': parts[1].strip(),
                            'tag': parts[2].strip()
                        })
    
        except UnicodeDecodeError:
            raise ValueError(f"File {file_path} must be UTF-8 encoded")
        except Exception as e:
            raise RuntimeError(f"Error reading file {file_path}: {str(e)}")
    
        if not records:
            raise ValueError(f"No valid data found in {file_path}")
    
        return records
    
    def _process_data(self):
        
        for record in self.records:
            tag = record.get('tag', '').strip()
            movie_id = record.get('movieId')
            
            if not tag:
                continue
            if tag not in self.tags_stats:
                self.tags_stats[tag] = {
                    'word_count': len(tag.split()),
                    'char_count':len(tag),
                    'popularity': 0
                }
            self.tags_stats[tag]['popularity'] +=1
            
            if movie_id not in self.movie_tags:
                self.movie_tags[movie_id] = []
            
            if tag not in self.movie_tags[movie_id]:
                self.movie_tags[movie_id].append(tag)
                
        
    def most_words(self, n):
        """
        The method returns top-n tags with most words inside. It is a dict 
 where the keys are tags and the values are the number of words inside the tag.
 Drop the duplicates. Sort it by numbers descendingly.
        """
        tags = {tag: stats['word_count'] for tag, stats in self.tags_stats.items()}
        big_tags = dict(sorted(tags.items(), key=lambda x: (-x[1], x[0]))[:n])
        return big_tags

    def longest(self, n):
        """
        The method returns top-n longest tags in terms of the number of characters.
        It is a list of the tags. Drop the duplicates. Sort it by numbers descendingly.
        """
        tags = [(tag, stats['char_count']) for tag, stats in self.tags_stats.items()]
        sorted_tags = sorted(tags, key=lambda x: (-x[1], x[0]))
        big_tags =[tag[0] for tag in sorted_tags[:n]]
        return big_tags

    def most_words_and_longest(self, n):
        """
        The method returns the intersection between top-n tags with most words inside and 
        top-n longest tags in terms of the number of characters.
        Drop the duplicates. It is a list of the tags.
        """
        words_set = set(self.most_words(n).keys())
        longest_set = set(self.longest(n))
        big_tags = sorted(words_set & longest_set)
        return big_tags
        
    def most_popular(self, n):
        """
        The method returns the most popular tags. 
        It is a dict where the keys are tags and the values are the counts.
        Drop the duplicates. Sort it by counts descendingly.
        """
        tags = {tag: stats['popularity'] for tag, stats in self.tags_stats.items()}
        popular_tags = dict(sorted(tags.items(), key=lambda x: (-x[1], x[0]))[:n])
        return popular_tags
        
    def tags_with(self, word):
        """
        The method returns all unique tags that include the word given as the argument.
        Drop the duplicates. It is a list of the tags. Sort it by tag names alphabetically.
        """
        word_lower = word.lower()
        tags_with_word = sorted([tag for tag in self.tags_stats 
                     if word_lower in tag.lower()])
        return tags_with_word
class TestTags:
    """Тесты для класса Tags."""

    @staticmethod
    @pytest.fixture
    def sample_tags_file(tmp_path):
        """Фикстура: создаёт CSV-файл с тестовыми данными."""
        test_data = """userId,movieId,tag
1,101,action movie
2,101,action packed
3,102,sci-fi adventure
4,103,classic drama
5,101,action
6,104,sci-fi
7,102,adventure film
8,105,classic
9,101,action packed
10,106,comedy
"""
        file_path = os.path.join(tmp_path, "test_tags.csv")
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(test_data)
        return file_path

    def test_initialization(self, sample_tags_file):
        """Проверяет инициализацию класса."""
        tags = Tags(sample_tags_file)
        assert len(tags.records) == 10
        assert isinstance(tags.tags_stats, collections.defaultdict)

    def test_most_words(self, sample_tags_file):
        """Проверяет most_words()."""
        tags = Tags(sample_tags_file)
        result = tags.most_words(3)
        # Ожидаем, что в топ-3 будут теги с 2 словами, но порядок может варьироваться
        assert all(count == 2 for count in result.values())
        assert len(result) == 3

    def test_longest(self, sample_tags_file):
        """Проверяет longest()."""
        tags = Tags(sample_tags_file)
        result = tags.longest(3)
        # Ожидаем, что в топ-3 будут теги длиной 13 или 14 символов
        expected_lengths = [14, 14, 13]  
        assert all(len(tag) >= 13 for tag in result)
        assert len(result) == 3

    def test_most_popular(self, sample_tags_file):
        """Проверяет most_popular()."""
        tags = Tags(sample_tags_file)
        result = tags.most_popular(2)
        assert result["action packed"] == 2

    def test_tags_with(self, sample_tags_file):
        """Проверяет tags_with()."""
        tags = Tags(sample_tags_file)
        result = tags.tags_with("action")
        assert result == ["action", "action movie", "action packed"]

    def test_empty_file(self, tmp_path):
        """Проверяет обработку пустого файла."""
        empty_file = os.path.join(tmp_path, "empty.csv")
        with open(empty_file, 'w', encoding='utf-8') as f:
            f.write("userId,movieId,tag\n")  # Только заголовок
        
        with pytest.raises(ValueError):
            Tags(empty_file)

    def test_limit(self, sample_tags_file):
        """Проверяет параметр limit."""
        tags = Tags(sample_tags_file, limit=5)
        assert len(tags.records) == 5
        
def main():
    try:
        analyzer = Tags('data/tags.csv')
        
        print("Топ-5 тегов по количеству слов:")
        print(analyzer.most_words(5))
        
        print("\nТоп-10 самых длинных тегов:")
        print(analyzer.longest(10))
        
        print("\nПересечение топ-5 тегов по словам и длине:")
        print(analyzer.most_words_and_longest(5))
        
        print("\nТоп-20 самых популярных тегов:")
        print(analyzer.most_popular(20))
        
        print('\nТеги, содержащие "python":')
        print(analyzer.tags_with("python"))
        
    except Exception as e:
        print(f"Ошибка: {str(e)}")
    
    
if __name__ == "__main__":
    main()
    pytest.main([__file__, "-v"])
