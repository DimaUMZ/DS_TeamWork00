#!/usr/bin/env python3
import os, sys, urllib, requests, json, collections, functools, datetime, re
import pytest
from bs4 import BeautifulSoup
import tempfile

    
# PEP 257
# PEP 8   
class Ratings:
    """
    Анализирует данные из ratings.csv и movies.csv, предоставляет методы для работы с рейтингами фильмов.
    
    Attributes:
        path_to_the_file (str): Путь к файлу с данными
        movies (Ratings.Movies): Внешний класс для работы с данными о фильмах
    """
    def __init__(self, movies_path=None, ratings_path=None):
        """
        Инициализирует объект Ratings.
        
        Args:
            movies_path (str, optional): Путь к файлу с данными. По умолчанию None.
            ratings_path (str, optional): Путь к файлу с данными. По умолчанию None.
        """
        self.movies_path = movies_path if movies_path else "data/movies.csv"
        self.ratings_path = ratings_path if ratings_path else "data/ratings.csv"
        self.movies = self.Movies(self.movies_path, self.ratings_path)
        
    class Movies:  
        """
        Вложенный класс для работы с данными о фильмах и рейтингах.
        
        Attributes:
            path_to_the_file (str): Путь к файлу с данными
            moovies_dict (dict): Словарь с данными о фильмах
            ratings_dict (defaultdict): Словарь с рейтингами пользователей
        """
        def __init__(self, movies_path, ratings_path):
            """
            Инициализирует объект Movies.
            
            Args:
                path_to_the_file (str, optional): Путь к файлу с данными. По умолчанию None.
            """
            self.movies_path = movies_path
            self.ratings_path = ratings_path
            self.moovies_dict = {}
            self.ratings_dict = collections.defaultdict(list)
            self._load_movies_data()
            self._load_ratings_data()
            
#---------------------------------------------------------------------------------------------------------------------------# 
        
        def _load_movies_data(self, flag = 1000):
            """
            Загружает данные о фильмах из файла в moovies_dict.
            
            Формат данных:
                {movie_id: {'title': {title: year}, 'genres': [genre1, genre2, ...]}}
            
            Raises:
                FileNotFoundError: Если файл не найден
                ValueError: Если данные в файле некорректны
            """
            try:
                count = 0
                if not os.path.isfile(self.movies_path):
                    raise FileNotFoundError(f"Файл не найден {self.movies_path}")
                
                with open(self.movies_path, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    has_header = first_line == 'movieId,title,genres'
                    
                    if not has_header:
                        f.seek(0)
                        
                    for line in f:                        
                        if count == flag:
                            break
                        count += 1
                        
                        in_quotes = False
                        modified_line = []
                        for char in line.strip():
                            if char == '"':
                                in_quotes = not in_quotes
                            if char == ',' and in_quotes:
                                modified_line.append('\t')  # Временная замена запятой внутри кавычек
                            else:
                                modified_line.append(char)
                        modified_line = ''.join(modified_line)
                        
                        parts = modified_line.split(',')
                        if len(parts) != 3:
                            print(f'Неверное количество данных в строке: {line}')
                            continue
                        
                        title = parts[1].replace('\t', ',').strip('"') # Восстанавливаем запятые в названии
                        
                        try:
                            movie_id = int(parts[0])
                            genres = parts[2].split('|')
                            
                            year_match = re.search(r'\((\d{4})\)', title)
                            year = int(year_match.group(1)) if year_match else None
                            
                            self.moovies_dict[movie_id] = {
                                'title': {title: year},
                                'genres': genres
                            }
                        except ValueError as e:
                            print(f'Некорректные данные в строке: {line}. Ошибка: {e}')
                            continue
                            
            except Exception as e:
                print(f"Ошибка загрузки movies.csv: {e}")
                raise
    
        @functools.cached_property
        def cached_movies_data(self):
            """
            Возвращает кэшированную версию moovies_dict.
            
            Returns:
                dict: Копия moovies_dict
            """
            return dict(self.moovies_dict)        

#-------------------------------------------------------------------------------------------------#     

        def _load_ratings_data(self, flag = 1000):
            """
            Загружает данные о рейтингах из файла в ratings_dict.
            
            Формат данных:
                {user_id: [{'movie_id': int, 'rating': float, 'timestamp': int}, ...]}
            
            Raises:
                FileNotFoundError: Если файл не найден
                ValueError: Если данные в файле некорректны
            """
            count = 0
            try:
                if not os.path.isfile(self.ratings_path):
                    raise FileNotFoundError(f"Файл не найден: {self.ratings_path}")
                
                with open(self.ratings_path, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    has_header = first_line == 'userId,movieId,rating,timestamp'
                    
                    if not has_header:
                        f.seek(0)
                        
                    for line in f:
                        if count == flag:
                            break
                        count += 1
                        parts = line.strip().split(',')
                        if len(parts) != 4:
                            # print(f"parts")   # OTLADKA
                            continue
                            
                        try:
                            user_id = int(parts[0])
                            movie_id = int(parts[1])
                            rating = float(parts[2])
                            timestamp = int(parts[3])
                            
                            self.ratings_dict[user_id].append({
                                'movie_id': movie_id,
                                'rating': rating,
                                'timestamp': timestamp
                            })
                        except ValueError:
                            continue
                            
            except Exception as e:
                print(f"Ошибка загрузки ratings.csv: {e}")
                raise
            
#-------------------------------------------------------------------------------------------------------#            
            
        @functools.cached_property
        def cached_ratings_data(self):
            """
            Возвращает кэшированную версию ratings_dict.
            
            Returns:
                dict: Копия ratings_dict
            """
            return dict(self.ratings_dict)    
            
#---------------------------------------------------------------------------------------------------#            
     
        def dist_by_year(self) -> dict:
            """
            Возвращает распределение фильмов по годам выпуска.
            
            Returns:
                dict: {год: количество_фильмов}, отсортированный по годам по убыванию
            """
            year_counts = collections.defaultdict(int)            
            for movie_data in self.moovies_dict.values():
                year = list(movie_data['title'].values())[0]
                if year:
                    year_counts[year] += 1
            return dict(sorted(year_counts.items(), reverse=True)[:5])

#-------------------------------------------------------------------------------------------------#
        
        def dist_by_rating(self) -> dict:
            """
            Возвращает распределение рейтингов.
            
            Returns:
                dict: {рейтинг: количество_оценок}, отсортированный по рейтингам по возрастанию
            """
            try:
                rating_counts = collections.defaultdict(int)
                for ratings in self.ratings_dict.values():
                    for rating_data in ratings:
                        rating_counts[rating_data['rating']] += 1
                return dict(sorted(rating_counts.items()))
            except Exception as e:
                print(f"WARNING: {e}")
                raise
        
#-----------------------------------------------------------------------------------------------------------------------#        
        @functools.lru_cache(maxsize=32)       
        def top_by_num_of_ratings(self, n) -> dict:
            """
            Возвращает топ-n фильмов по количеству оценок.
            
            Args:
                n (int): Количество фильмов для возврата
                
            Returns:
                dict: {название_фильма, количество_оценок}, отсортированный по убыванию количества
            """
            movie_counts = collections.defaultdict(int)
            for ratings in self.ratings_dict.values():
                for rating_data in ratings:
                    movie_id = rating_data['movie_id']
                    if movie_id in self.moovies_dict:
                        title = list(self.moovies_dict[movie_id]['title'].keys())[0]
                        movie_counts[title] += 1
            
            top_movies = sorted(movie_counts.items(), 
                                key=lambda item: item[1],    
                                reverse=True)[:n]                                      
            
            return dict(top_movies)
  
#----------------------------------------------------------------------------------------------------------------------#  
        def _get_dict_for_two_func(self) -> dict:
            """
            Внутренний метод для создания словаря рейтингов фильмов.
            
            Returns:
                dict: {movie_id: [rating1, rating2, ...]}
            """
            movie_ratings = collections.defaultdict(list)
            for ratings in self.ratings_dict.values():
                for rating_data in ratings:
                    movie_ratings[rating_data['movie_id']].append(rating_data['rating'])
            return dict(movie_ratings)
#---------------------------------------------------------------------------------------------------------------------------------------#        
        def top_by_ratings(self, n, metric='average') -> dict:                        
            """
            Возвращает топ-n фильмов по средней оценке или медиане оценок.
            
            Args:
                n (int): Количество фильмов для возврата
                metric (str): 'average' для среднего значения или 'median' для медианы
                
            Returns:
                dict: {название_фильма: значение_метрики}, отсортированный по убыванию значения
                
            Raises:
                ValueError: Если передан неверный metric
            """
            movie_ratings = self._get_dict_for_two_func()
            movie_scores = {}
            
            for movie_id, ratings in movie_ratings.items():
                if movie_id not in self.moovies_dict:
                    continue
                    
                title = list(self.moovies_dict[movie_id]['title'].keys())[0]
                
                if metric == 'average':
                    score = sum(ratings) / len(ratings)
                elif metric == 'median':
                    sorted_ratings = sorted(ratings)
                    mid = len(sorted_ratings) // 2
                    score = (sorted_ratings[mid] if len(sorted_ratings) % 2 != 0 
                            else (sorted_ratings[mid-1] + sorted_ratings[mid]) / 2)
                else:
                    raise ValueError("Метрика должна быть 'average' или 'median'")
                
                movie_scores[title] = round(score, 2)
            
            top_movies = dict(sorted(
                movie_scores.items(),
                key=lambda item: item[1], 
                reverse=True)[:n])
 
            return top_movies
#-----------------------------------------------------------------------------------------------------------------------#       
        def top_controversial(self, n):
            """
            Возвращает топ-n самых противоречивых фильмов по дисперсии оценок.
            
            Args:
                n (int): Количество фильмов для возврата
                
            Returns:
                dict: {название_фильма: дисперсия}, отсортированный по убыванию дисперсии
            Note:
                Фильмы с менее чем 2 оценками исключаются (невозможно вычислить дисперсию)
                Дисперсия округляется до 2 знаков после запятой
            """
            movie_ratings = self._get_dict_for_two_func() 
            movie_variances = {}
            for movie_id, ratings in movie_ratings.items():
                if movie_id in self.moovies_dict and len(ratings) > 1:
                    title = list(self.moovies_dict[movie_id]['title'].keys())[0]
                    mean = sum(ratings) / len(ratings)
                    sum_sq_dev = sum((x - mean) ** 2 for x in ratings)
                    variance = sum_sq_dev / len(ratings)
                    movie_variances[title] = round(variance, 2)
            top_movies = dict(sorted(
                movie_variances.items(),
                key=lambda item: item[1],
                reverse=True)[:n])
            
            return top_movies
#----------------------------------------------------------------------------------------------------------#

        def bonus_movies_with_few_ratings(self, max_ratings=2):
            """
            Возвращает словарь фильмов с количеством оценок меньше указанного значения.
            
            Args:
                max_ratings (int): Максимальное количество оценок для включения в список (по умолчанию 2)
                
            Returns:
                dict: {название_фильма: количество_оценок}, 
                      отсортированный по количеству оценок (по возрастанию)
            """
            movie_ratings_count = collections.defaultdict(int)
            
            for ratings in self.ratings_dict.values():
                for rating_data in ratings:
                    movie_id = rating_data['movie_id']
                    movie_ratings_count[movie_id] += 1
            
            result = {}
            for movie_id, count in movie_ratings_count.items():
                if count <= max_ratings and movie_id in self.moovies_dict:
                    title = list(self.moovies_dict[movie_id]['title'].keys())[0]
                    result[title] = count
            
            return dict(sorted(result.items(), key=lambda item: item[1])[:5])

#----------------------------------------------------------------------------------------------------------#
    class Users(Movies):

        def __init__(self, movies_path, ratings_path):
            super().__init__(movies_path, ratings_path)                          
#-------------------------------------------------------------------------------------------------------#         
        def user_like(self):
            """
            Возвращает количество оценок, оставленных каждым пользователем,
            отсортированное по убыванию количества.
            
            Returns:
                dict: {user_id: количество_оценок}, отсортированный по убыванию
                Пример: {123: 50, 456: 32, 789: 12}
            """
            user_counts = collections.defaultdict(int)
            for user_id, ratings in self.ratings_dict.items():
                user_counts[user_id] = len(ratings)
            return dict(sorted(user_counts.items(), 
                             key=lambda x: x[1], 
                             reverse=True))
#--------------------------------------------------------------------------------------------------------------#
        def user_controversial(self, metric='average'):
            """
            Вычисляет средний или медианный рейтинг для каждого пользователя.
            
            Args:
                metric (str): 'average' для среднего значения или 'median' для медианы
                
            Returns:
                dict: {user_id: score}, отсортированный по score по убыванию
                
            Raises:
                ValueError: Если metric не 'average' или 'median'
            """
            user_scores = collections.defaultdict(float)
            
            for user_id, ratings in self.ratings_dict.items():
                if not ratings:
                    continue
                    
                rating_values = [r['rating'] for r in ratings]
                
                if metric == 'average':
                    score = sum(rating_values) / len(rating_values)
                elif metric == 'median':
                    sorted_ratings = sorted(rating_values)
                    mid = len(sorted_ratings) // 2
                    score = (sorted_ratings[mid] if len(sorted_ratings) % 2 != 0 
                            else (sorted_ratings[mid-1] + sorted_ratings[mid]) / 2)
                else:
                    raise ValueError("Метрика должна быть 'average' или 'median'")
                
                user_scores[user_id] = round(score, 2)
            
            return dict(sorted(user_scores.items(), 
                             key=lambda x: x[1], 
                             reverse=True))
            
#-------------------------------------------------------------------------------------------------------------------------------#

        def user_top_variance(self, n):
                """
                Returns топ-n пользователей с наибольшей разницей в рейтингах.
                
                Args:
                    n (int): Количество пользователей, которые должны вернуться
                    
                Returns:
                    dict: {user_id: variance}, сортировка по дисперсии в порядке убывания
                """
                user_variances = {}
                for user_id, ratings in self.ratings_dict.items():
                    if len(ratings) < 2:
                        continue  
                    rating_values = [r['rating'] for r in ratings]
                    mean = sum(rating_values) / len(rating_values)
                    variance = sum((x - mean) ** 2 for x in rating_values) / len(rating_values)
                    user_variances[user_id] = round(variance, 2)
                
                return dict(sorted(user_variances.items(), 
                            key=lambda x: x[1], 
                            reverse=True)[:n])
                
#---------------------------------------------------------------------------------------------------------------------------------#

        def bonus_user_favorite_word(self, word='ass'):
                """
                Подсчитывает, сколько раз определенное слово встречается в названиях фильмов, оцененных каждым пользователем.
                
                Args:
                    word (str): слово для поиска в названиях фильмов.
                    
                Returns:
                    dict: {user_id: count}, отсортированный по количеству в порядке убывания
                """
                user_word_counts = collections.defaultdict(int)
                word = word.lower()
                
                for user_id, ratings in self.ratings_dict.items():
                    for rating in ratings:
                        movie_id = rating['movie_id']
                        if movie_id in self.moovies_dict:
                            title = list(self.moovies_dict[movie_id]['title'].keys())[0].lower()
                            if word in title:
                                user_word_counts[user_id] += 1
                
                return dict(sorted(user_word_counts.items(),
                                key=lambda x: x[1],
                                reverse=True))
            
#----------------------------------------------------------------------------------------------------------------------#

class Movies:
    def __init__(self, path_to_the_file):
          
        self.movies_path = path_to_the_file if path_to_the_file else "data/movies.csv"
        self.moovies_dict = {}
        self._load_movies_data()
        
#----------------------------------------------------------------------------------------------------------------------#
    
    def _load_movies_data(self, flag = 1000):
        """
        Загружает данные о фильмах из файла в moovies_dict.
        
        Формат данных:
            {movie_id: {'title': {title: year}, 'genres': [genre1, genre2, ...]}}
        
        Raises:
            FileNotFoundError: Если файл не найден
            ValueError: Если данные в файле некорректны
        """
        try:
            count = 0
            if not os.path.isfile(self.movies_path):
                raise FileNotFoundError(f"Файл не найден {self.movies_path}")
            
            with open(self.movies_path, "r", encoding="utf-8") as f:
                first_line = f.readline().strip()
                has_header = first_line == 'movieId,title,genres'
                
                if not has_header:
                    f.seek(0)
                    
                for line in f:                        
                    if count == flag:
                        break
                    count += 1
                    
                    in_quotes = False
                    modified_line = []
                    for char in line.strip():
                        if char == '"':
                            in_quotes = not in_quotes
                        if char == ',' and in_quotes:
                            modified_line.append('\t') 
                        else:
                            modified_line.append(char)
                    modified_line = ''.join(modified_line)
                    
                    parts = modified_line.split(',')
                    if len(parts) != 3:
                        print(f'Неверное количество данных в строке: {line}')
                        continue
                    
                    title = parts[1].replace('\t', ',').strip('"') 
                    
                    try:
                        movie_id = int(parts[0])
                        genres = parts[2].split('|')
                        
                        year_match = re.search(r'\((\d{4})\)', title)
                        year = int(year_match.group(1)) if year_match else None
                        
                        self.moovies_dict[movie_id] = {
                            'title': {title: year},
                            'genres': genres
                        }
                    except ValueError as e:
                        print(f'Некорректные данные в строке: {line}. Ошибка: {e}')
                        continue
                        
        except Exception as e:
            print(f"Ошибка загрузки movies.csv: {e}")
            raise

    @functools.cached_property
    def cached_movies_data(self):
        """
        Возвращает кэшированную версию moovies_dict.
        
        Returns:
            dict: Копия moovies_dict
        """
        return dict(self.moovies_dict) 
    
#--------------------------------------------------------------------------------------------------------------------------#      
        
    def dist_by_release(self):
        """
        Возвращает распределение фильмов по годам выпуска.
        
        Returns:
            dict: {год: количество_фильмов}, отсортированный по убыванию количества
        """
        release_years_first = collections.defaultdict(int)
        for movieid in self.moovies_dict.values():
            year = list(movieid['title'].values())[0]
            if year is not None:
                release_years_first[year] += 1
        release_years = dict(sorted(
            release_years_first.items(),
            key=lambda x: (-x[1], x[0])
        ))    
            
        return release_years
    
#----------------------------------------------------------------------------------------------------------------------------------#
    
    def dist_by_genres(self):
        """
        Метод возвращает словарь, где ключи - жанры, а значения - количество фильмов.
        Сортировка по количеству фильмов в порядке убывания.
        
        Returns:
            dict: {жанр: количество}, отсортированный по убыванию количества
        """
        genres_count = collections.defaultdict(int)    
        for movie_data in self.moovies_dict.values():
            if isinstance(movie_data["genres"], str):
                genres = movie_data["genres"].strip("[]").replace("'", "").split(", ")
            else:
                genres = movie_data["genres"]
            for genre in genres:
                if genre:  
                    genres_count[genre] += 1
        
        sorted_genres = sorted(genres_count.items(), 
                            key=lambda x: (-x[1], x[0]))
        
        return dict(sorted_genres)
    
#----------------------------------------------------------------------------------------------------------------------------#
        
    def most_genres(self, n):
        """
        Возвращает топ-n фильмов с наибольшим количеством жанров.
        
        Args:
            n (int): Количество фильмов для возврата
            
        Returns:
            dict: {название_фильма: количество_жанров}, 
                отсортированный по количеству жанров (убывание)
                
        Raises:
            ValueError: Если n не положительное целое число
        """
        if not isinstance(n, int) or n <= 0:
            raise ValueError("n должно быть положительным целым числом")
        
        movies_with_genres = {}
        
        for movie_data in self.moovies_dict.values():

            if isinstance(movie_data["genres"], str):
                genres = movie_data["genres"].strip("[]").replace("'", "").split(", ")
            else:
                genres = movie_data["genres"]
                
            title = list(movie_data['title'].keys())[0]
            
            valid_genres = [g for g in genres if g]
            
            if valid_genres: 
                movies_with_genres[title] = len(valid_genres)
        
        sorted_movies = sorted(movies_with_genres.items(),
                            key=lambda x: (-x[1], x[0]))[:n]
        
        return dict(sorted_movies)
    
#-------------------------------------------------------------------------------------------------------------------#

    def bonus_single_genre_movies(self, n=5):
        """
        Возвращает словарь фильмов, у которых только один жанр.
        
        Returns:
            dict: {название_фильма: жанр}, отсортированный по названиям фильмов
        """
        single_genre_movies = {}
        
        for movie_data in self.moovies_dict.values():
            if isinstance(movie_data["genres"], str):
                genres = movie_data["genres"].strip("[]").replace("'", "").split(", ")
            else:
                genres = movie_data["genres"]
            
            valid_genres = [g for g in genres if g]
            
            if len(valid_genres) == 1:
                title = list(movie_data['title'].keys())[0]
                single_genre_movies[title] = valid_genres[0]
        
        return dict(sorted(single_genre_movies.items())[:n])  
    
#-------------------------------------------------TAGS------------------------------------------------------------------------------#                       
class Tags:
    """
    Класс для работы с тегами фильмов из файла tags.csv.
    
    Позволяет анализировать теги по различным критериям:
    - количеству слов в теге
    - длине тега в символах
    - популярности тегов
    - поиску тегов по ключевым словам
    
    Attributes:
        records (list): Список словарей с загруженными данными о тегах
        tags_stats (defaultdict): Статистика по тегам (количество слов, символов, популярность)
        movie_tags (defaultdict): Сопоставление movieId с соответствующими тегами
    """    
    def __init__(self, path_to_the_file, limit=1000):
        """
        Инициализирует объект Tags и загружает данные из файла.
        
        Args:
            path_to_the_file (str): Путь к файлу tags.csv
            limit (int, optional): Максимальное количество записей для загрузки. По умолчанию 1000.
            
        Raises:
            FileNotFoundError: Если файл не существует
            ValueError: Если файл имеет неверную кодировку или не содержит данных
            RuntimeError: При ошибках чтения файла
        """
        if not os.path.isfile(path_to_the_file):
            raise FileNotFoundError(f"The file {path_to_the_file} does not exist")
        
        self.records = self._load_data(path_to_the_file, limit)
        self.tags_stats = collections.defaultdict(lambda: {'word_count': 0, 'char_count': 0, 'popularity': 0})
        self.movie_tags = collections.defaultdict(set)
        self._process_data()

#----------------------------------------------------------------------------------------------------------------------------------#
    
    def _load_data(self, file_path, limit):
        """
        Внутренний метод для загрузки данных из CSV-файла.
        
        Args:
            file_path (str): Путь к файлу
            limit (int): Лимит записей для загрузки
            
        Returns:
            list: Список словарей с данными о тегах
            
        Raises:
            ValueError: Если файл содержит неверные данные или пуст
        """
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
    
#------------------------------------------------------------------------------------------------------------------------------------#

    def _process_data(self):
        """
        Внутренний метод для обработки загруженных данных.
        Заполняет словари tags_stats и movie_tags.
        """
        for record in self.records:
            tag = record.get('tag', '').strip()
            movie_id = record.get('movieId')
            
            if not tag:
                continue
                
            if tag not in self.tags_stats:
                self.tags_stats[tag] = {
                    'word_count': len(tag.split()),
                    'char_count': len(tag),
                    'popularity': 0
                }
            self.tags_stats[tag]['popularity'] += 1
            
            self.movie_tags[movie_id].add(tag)

#-------------------------------------------------------------------------------------------------------------#                
        
    def most_words(self, n) -> dict:
        """
        Возвращает топ-n тегов с наибольшим количеством слов.
        
        Args:
            n (int): Количество тегов для возврата
            
        Returns:
            dict: {тег: количество_слов}, отсортированный по убыванию количества слов
        """
        tags = {tag: stats['word_count'] for tag, stats in self.tags_stats.items()}
        big_tags = dict(sorted(tags.items(), key=lambda x: (-x[1], x[0]))[:n])
        
        return big_tags
    
#--------------------------------------------------------------------------------------------------------------#

    def longest(self, n) -> list:
        """
        Возвращает топ-n самых длинных тегов (по количеству символов).
        
        Args:
            n (int): Количество тегов для возврата
            
        Returns:
            list: Список тегов, отсортированный по убыванию длины
        """
        tags = [(tag, stats['char_count']) for tag, stats in self.tags_stats.items()]
        sorted_tags = sorted(tags, key=lambda x: (-x[1], x[0]))
        big_tags =[tag[0] for tag in sorted_tags[:n]]
        
        return big_tags
    
#--------------------------------------------------------------------------------------------------------------#    

    def most_words_and_longest(self, n) -> list:
        """
        Возвращает пересечение топ-n тегов по количеству слов и топ-n по длине.
        
        Args:
            n (int): Количество тегов для сравнения
            
        Returns:
            list: Отсортированный по алфавиту список общих тегов
        """
        words_set = set(self.most_words(n).keys())
        longest_set = set(self.longest(n))
        big_tags = sorted(words_set & longest_set)
        
        return big_tags
    
#-----------------------------------------------------------------------------------------------------------------#
        
    def most_popular(self, n):
        """
        Возвращает самые популярные теги (по количеству использований).
        
        Args:
            n (int): Количество тегов для возврата
            
        Returns:
            dict: {тег: количество_использований}, отсортированный по убыванию популярности
        """
        tags = {tag: stats['popularity'] for tag, stats in self.tags_stats.items()}
        popular_tags = dict(sorted(tags.items(), key=lambda x: (-x[1], x[0]))[:n])
        
        return popular_tags
#------------------------------------------------------------------------------------------------------------------#    
    
        
    def tags_with(self, word):
        """
        Возвращает теги, содержащие указанное слово (без учета регистра).
        
        Args:
            word (str): Слово для поиска в тегах
            
        Returns:
            list: Отсортированный по алфавиту список подходящих тегов
        """
        word_lower = word.lower()
        tags_with_word = sorted([tag for tag in self.tags_stats 
                     if word_lower in tag.lower()])
        
        return tags_with_word

#-------------------------------------------LINKS----------------------------------------------------------------------------#   

class Links:
    """Класс для работы с данными о фильмах, получения информации с IMDB и анализа статистики."""
    
    def __init__(self, path_to_the_file):
        """Инициализирует объект и загружает данные из CSV-файла.
        
        Args:
            path_to_the_file (str): Путь к CSV-файлу с данными о фильмах
        """
        self.contents = list()
        with open(path_to_the_file, "r") as file:
            next(file)
            for i in range(100):  
                self.contents.append(file.readline())
                
#---------------------------------------------------------------------------------------------------#

    def fill_list(self) -> list:
        """Создает список ID фильмов из загруженных данных.
        
        Returns:
            list: Список ID фильмов
        """
        try:
            list = []
            for line in self.contents:
                l = line.split(',')
                list.append(l[0])
            return list
        except Exception as e:
            raise Exception(f'WARNING!!! fill_list {e}')
    
#---------------------------------------------------------------------------------------------#    
    
    def money_to_int(self, string) -> int:
        """Преобразует денежную строку в целое число.
        
        Args:
            string (str): Строка с денежной суммой (например "$1,000,000")
            
        Returns:
            int: Числовое значение суммы
        """
        try:
            if string == None or string == '': string = 0
            else:
                string = "".join(filter(str.isdigit, string))
                string = int(string)
            return string
        except ValueError:
            raise ValueError("WARNING!!!! money_to_int")
    
#--------------------------------------------------------------------------------------------------------------------------#
    
    def time_to_int(self, time) -> int:
        """Преобразует строку времени в минуты (целое число).
        
        Args:
            time (str): Строка с временем (например "2 hours 30 minutes")
            
        Returns:
            int: Время в минутах
        """
        try:
            time = time.split("minute")[0]
            if "hours" in time: 
                time = time.split("hours")
                time = int(time[0]) * 60 + int(time[1])
            elif "hour" in time:
                time = time.split("hour")
                time = int(time[0]) * 60 + int(time[1])
            else:
                time = int(time)
            return time
        except ValueError:
            raise ValueError('WARNING!!!! time_to_int')
    
#-----------------------------------------------------------------------------------------------------------------------------------#    

    def get_imdb(self, list_of_movies, list_of_fields):
        #print(f"Debug: list_of_movies={list_of_movies}, list_of_fields={list_of_fields}")
        movieid = imdbid = title = director = budget = gross_worldwide = runtime = None
        list_of_available_fields = ["movieid", "imdbid", "title", "director", "budget", "gross worldwide", "runtime"]
        for i in range(len(list_of_fields)):
            list_of_fields[i] = list_of_fields[i].lower()
            if list_of_fields[i] not in list_of_available_fields:
                print("Available fields are:", list_of_available_fields)
                raise 
        result = [[] for _ in range(len(list_of_movies))]
        for i in range(len(list_of_movies)):
            movieid = imdbid = title = director = budget = gross_worldwide = runtime = None
            movieid = list_of_movies[i]
            for line in self.contents:
                l = line.split(',')
                if int(list_of_movies[i]) == int(l[0]):
                    imdbid = l[1]
                    break
            
            url = f"http://www.imdb.com/title/tt{imdbid}/"
            headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.5"}
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            if 'title' in list_of_fields: title = soup.find("h1").get_text(strip=True) if soup.find("h1") else None # type: ignore

            if 'director' in list_of_fields: 
                director_section = soup.find('a', href=lambda x: x and 'tt_ov_1_1' in x) # type: ignore
                if director_section:
                    director = director_section.get_text(strip=True)
                
            if 'budget' or 'gross worldwide' in list_of_fields: 
                for li in soup.find_all("li", class_="ipc-metadata-list__item"):
                    text = li.get_text(strip=True)
                    if "Budget" in text:
                        budget = text.split("Budget")[-1].strip()
                        if "(estimated)" in budget:
                            budget = budget.split("(estimated)")[0].strip()
                    elif "Gross worldwide" in text:
                        gross_worldwide = text.split("Gross worldwide")[-1].strip()

            if 'runtime' in list_of_fields: 
                if runtime_span := soup.find("span", string="Runtime"):
                    runtime = runtime_span.find_next("div").get_text(strip=True) # type: ignore

            result[i].append(int(movieid))
            for field in list_of_fields:
                if field == "imdbid": result[i].append(imdbid)
                elif field == "title": result[i].append(title)
                elif field == "director": result[i].append(director)
                elif field == "budget": result[i].append(budget)
                elif field == "gross worldwide": result[i].append(gross_worldwide)
                elif field == "runtime": result[i].append(runtime)
        result = sorted(result, key=lambda x: x[0], reverse=True)
        
        return result
#------------------------------------------------------------------------------------------------------------#
    
    def top_directors(self, n) -> dict:
        """Возвращает топ-N режиссеров по количеству фильмов.
        
        Args:
            n (int): Количество режиссеров для возврата
            
        Returns:
            dict: {режиссер: количество_фильмов}, отсортированный по убыванию
        """
        try:
            result = dict()
            list_of_movies = self.fill_list()
            list_of_fields = ["movieid", "director"]

            data = self.get_imdb(list_of_movies, list_of_fields)
                    
            for line in data:
                if line[1] in result.keys():
                    temp = result.pop(line[1])
                    result[line[1]] = temp + 1
                else:
                    result[line[1]] = 1
            
            result = dict(sorted(result.items(), key=lambda item: item[1], reverse=True))
            result = dict(list(result.items())[:n])

            return result
        except Exception as e:
            raise Exception(f'WARNING! top_directors {e}')
    
#-----------------------------------------------------------------------------------------------------#

    def most_expensive(self, n) -> dict:
        """Возвращает топ-N самых дорогих фильмов.
        
        Args:
            n (int): Количество фильмов для возврата
            
        Returns:
            dict: {название_фильма: бюджет}, отсортированный по убыванию бюджета
        """
        try:
            result = dict()
            list_of_movies = self.fill_list()
            list_of_fields = ["title", "budget"]

            data = self.get_imdb(list_of_movies, list_of_fields)

            for line in data: 
                line[2] = self.money_to_int(line[2])
                result[line[1]] = line[2]

            result = dict(sorted(result.items(), key=lambda item: item[1], reverse=True))
            result = dict(list(result.items())[:n])

            return result
        except Exception as e:
            raise Exception(f'WARNING!!!! most_expensive {e}')
    
#--------------------------------------------------------------------------------------------------------#
    
    def most_profitable(self, n:int) -> dict:
        """Возвращает топ-N самых прибыльных фильмов (gross - budget).
        
        Args:
            n (int): Количество фильмов для возврата
            
        Returns:
            dict: {название_фильма: прибыль}, отсортированный по убыванию прибыли
        """
        result = dict()
        list_of_movies = self.fill_list()
        list_of_fields = ["title", "budget", "gross worldwide"]

        data = self.get_imdb(list_of_movies, list_of_fields)

        result = dict()

        for line in data: 
            line[2] = self.money_to_int(line[2])
            line[3] = self.money_to_int(line[3])
            result[line[1]] = line[3] - line[2]

        result = dict(sorted(result.items(), key=lambda item: item[1], reverse=True))
        result = dict(list(result.items())[:n])

        return result

#------------------------------------------------------------------------------------------------------#
    
    def longest(self, n) -> dict:
        """Возвращает топ-N самых длинных фильмов.
        
        Args:
            n (int): Количество фильмов для возврата
            
        Returns:
            dict: {название_фильма: длительность_в_минутах}, отсортированный по убыванию
        """
        result = dict()
        list_of_movies = self.fill_list()
        list_of_fields = ["title", "runtime"]

        data = self.get_imdb(list_of_movies, list_of_fields)

        result = dict()

        for line in data: 
            line[2] = self.time_to_int(line[2])
            result[line[1]] = line[2]

        result = dict(sorted(result.items(), key=lambda item: item[1], reverse=True))
        result = dict(list(result.items())[:n])

        return result

#---------------------------------------------------------------------------------------------------------------#
    
    def top_cost_per_minute(self, n) -> dict:
        """Возвращает топ-N фильмов с самой высокой стоимостью минуты.
        
        Args:
            n (int): Количество фильмов для возврата
            
        Returns:
            dict: {название_фильма: стоимость_минуты}, отсортированный по убыванию
        """
        result = dict()
        list_of_movies = self.fill_list()
        list_of_fields = ["title", "budget", "runtime"]

        data = self.get_imdb(list_of_movies, list_of_fields)

        result = dict()

        for line in data:
            line[2] = self.money_to_int(line[2])
            line[3] = self.time_to_int(line[3])
            if line[1] == 0:
                result[line[0]] = 0
            else:
                result[line[1]] = round(float(line[2] / line[3]), 2)

        result = dict(sorted(result.items(), key=lambda item: item[1], reverse=True))
        result = dict(list(result.items())[:n])

        return result
    
#----------------------------------------------------------------------------------------------------------------#
    
    def bonus_longest_by_dirs(self, n) -> dict:
        """Возвращает топ-N режиссеров по средней длине их фильмов.
        
        Args:
            n (int): Количество режиссеров для возврата
            
        Returns:
            dict: {режиссер: средняя_длина_фильмов}, отсортированный по убыванию
        """
        result = dict()
        list_of_movies = self.fill_list()
        list_of_fields = ["director", "runtime"]

        data = self.get_imdb(list_of_movies, list_of_fields)
        result = dict()

        for line in data:
            line[2] = self.time_to_int(line[2])
            if line[1] not in result:
                result[line[1]] = line[2]
            else:
                temp = result.pop(line[1])
                if isinstance(temp, list):
                    result[line[1]] = [temp.items(), line[2]] # type: ignore
                else:
                    result[line[1]] = [temp, line[2]]
        
        for key in result.keys():
            if isinstance(result[key], list):
                result[key] = int(sum(result[key])/len(result[key]))
        
        result = dict(sorted(result.items(), key=lambda item: item[1], reverse=True))
        result = dict(list(result.items())[:n])

        return result

 
#-----------------------------------------------------------------------------------------------------------------------#    

def main():
    '''Сборка кода'''
    sys.excepthook = handle_exception   # ловим все ошибки которые не обработали(малоли)
    try:          
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        
        print("Распределение фильмов по годам:")
        print(ratings.movies.dist_by_year())
        
        print("\nФильмы по количеству оценок:")
        print(ratings.movies.top_by_num_of_ratings(5))
        
        print("\nФильмы по средней оценке:")
        print(ratings.movies.top_by_ratings(5, 'average')) # median
        
        print("\nСамые противоречивые фильмы:")
        print(ratings.movies.top_controversial(5))
        
        print("\n(бонус)Фильмы с самым маленьким колическом оценок")
        print(ratings.movies.bonus_movies_with_few_ratings(5))  # Можно передать количество оценок, установлено 2
    
#-------------------------------------------------------------------------------------------------------------------------------------------------#    
        users = Ratings.Users("data/movies.csv", "data/ratings.csv")
        
        print("\nПользователи по количеству оценок:")
        print(users.user_like())
        
        print("\nПользователи по средней оценке:")
        print(users.user_controversial("average")) # median
        
        print("\nТоп пользователей с наибольшей разницей в рейтингах.")
        print(users.user_top_variance(5))    
        
        print(f"\n(бонус)Подсчитывает, сколько раз определенное слово встречается в названиях фильмов, оцененных каждым пользователем.")
        print(users.bonus_user_favorite_word())    # можно передать слово для поиска
    
#----------------------------------------------------------------------------------------------------------------------------------------------#    
        movie = Movies("data/movies.csv")
        
        print("\nКоличество фильмов по годам:")
        print(movie.dist_by_release())
        
        print("\nКоличество жанров фильмов:")
        print(movie.dist_by_genres())
        
        print("\nТоп фильмов с наибольшим количеством жанров")
        print(movie.most_genres(5))
        
        print("\n(бонус)Фильмы в которых только 1 жанр")
        print(movie.bonus_single_genre_movies())   # их до**я вывожу только 5, можно передать аргумент в параметр метода
    
#-----------------------------------------------------------TAGS--------------------------------------------------------------------------#
    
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
        
#---------------------------------------------------------------LINGS-------------------------------------------------------------------------#

        link = Links("links.csv")

        print('\nВозвращает топ-N режиссеров по количеству фильмов') 
        print(link.top_directors(5))

        print('\nВозвращает топ-N самых дорогих фильмов')
        print(link.most_expensive(5))

        print('\nВозвращает топ-N самых прибыльных фильмов (gross - budget)')
        print(link.most_profitable(5))

        print('\nВозвращает топ-N самых длинных фильмов')
        print(link.longest(5))

        print('\nВозвращает топ-N фильмов с самой высокой стоимостью минуты')
        print(link.top_cost_per_minute(5))

        print('\nВозвращает топ-N режиссеров по средней длине их фильмов.')
        print(link.bonus_longest_by_dirs(5))

    except Exception as e:
        print(f"Ошибка: {str(e)}")


#----------------------------------------------------------TEST_RATINGS---------------------------------------------------------------#
class Test_movies:
    """
    Класс для тестирования всех методов работы с фильмами и пользователями
    """
    
    @classmethod
    def setup_class(cls):
        """Инициализация тестовых данных"""
        cls.movie = Movies("data/movies.csv")
        cls.ratings = Ratings("data/movies.csv", "data/ratings.csv")
        cls.users = Ratings.Users("data/movies.csv", "data/ratings.csv")
    
    # Тесты для класса Movies
    @staticmethod
    def test_movies_dist_by_release():
        """Тест метода dist_by_release() класса Movies"""
        movie = Movies("data/movies.csv")
        result = movie.dist_by_release()
        
        assert isinstance(result, dict)
        assert all(isinstance(k, int) for k in result.keys())
        assert all(isinstance(v, int) for v in result.values())
        assert list(result.values()) == sorted(result.values(), reverse=True)

    @staticmethod
    def test_movies_dist_by_genres():
        """Тест метода dist_by_genres() класса Movies"""
        movie = Movies("data/movies.csv")
        result = movie.dist_by_genres()
        
        assert isinstance(result, dict)
        assert all(isinstance(k, str) for k in result.keys())
        assert all(isinstance(v, int) for v in result.values())
        assert list(result.values()) == sorted(result.values(), reverse=True)

    @staticmethod
    def test_movies_most_genres():
        """Тест метода most_genres() класса Movies"""
        movie = Movies("data/movies.csv")
        result = movie.most_genres(5)
        
        assert isinstance(result, dict)
        assert len(result) == 5
        assert list(result.values()) == sorted(result.values(), reverse=True)
        
        try:
            movie.most_genres(-1)
            assert False
        except ValueError:
            pass

    @staticmethod
    def test_movies_bonus_single_genre():
        """Тест бонусного метода bonus_single_genre_movies() класса Movies"""
        movie = Movies("data/movies.csv")
        result = movie.bonus_single_genre_movies()
        
        assert isinstance(result, dict)
        assert all(isinstance(v, str) for v in result.values())

    # Тесты для Ratings.Movies
    @staticmethod
    def test_ratings_movies_dist_by_year():
        """Тест метода dist_by_year() класса Ratings.Movies"""
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        result = ratings.movies.dist_by_year()
        
        assert isinstance(result, dict)
        assert len(result) <= 5
        assert list(result.keys()) == sorted(result.keys(), reverse=True)

    @staticmethod
    def test_ratings_movies_dist_by_rating():
        """Тест метода dist_by_rating() класса Ratings.Movies"""
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        result = ratings.movies.dist_by_rating()
        
        assert isinstance(result, dict)
        assert list(result.keys()) == sorted(result.keys())

    @staticmethod
    def test_ratings_movies_top_by_num_of_ratings():
        """Тест метода top_by_num_of_ratings() класса Ratings.Movies"""
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        result = ratings.movies.top_by_num_of_ratings(5)
        
        assert isinstance(result, dict)
        assert len(result) == 5
        assert list(result.values()) == sorted(result.values(), reverse=True)

    @staticmethod
    def test_ratings_movies_top_by_ratings():
        """Тест метода top_by_ratings() класса Ratings.Movies"""
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        
        # Тест для average
        result_avg = ratings.movies.top_by_ratings(5, 'average')
        assert isinstance(result_avg, dict)
        assert len(result_avg) == 5
        assert list(result_avg.values()) == sorted(result_avg.values(), reverse=True)
        
        # Тест для median
        result_med = ratings.movies.top_by_ratings(5, 'median')
        assert isinstance(result_med, dict)
        assert len(result_med) == 5
        
        # Тест для неверного параметра
        try:
            ratings.movies.top_by_ratings(5, 'invalid')
            assert False
        except ValueError:
            pass

    @staticmethod
    def test_ratings_movies_top_controversial():
        """Тест метода top_controversial() класса Ratings.Movies"""
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        result = ratings.movies.top_controversial(5)
        
        assert isinstance(result, dict)
        assert len(result) == 5
        assert list(result.values()) == sorted(result.values(), reverse=True)

    @staticmethod
    def test_ratings_movies_bonus_few_ratings():
        """Тест бонусного метода bonus_movies_with_few_ratings() класса Ratings.Movies"""
        ratings = Ratings("data/movies.csv", "data/ratings.csv")
        result = ratings.movies.bonus_movies_with_few_ratings(2)
        
        assert isinstance(result, dict)
        assert all(v <= 2 for v in result.values())
        assert list(result.values()) == sorted(result.values())

    # Тесты для Ratings.Users
    @staticmethod
    def test_ratings_users_user_like():
        """Тест метода user_like() класса Ratings.Users"""
        users = Ratings.Users("data/movies.csv", "data/ratings.csv")
        result = users.user_like()
        
        assert isinstance(result, dict)
        assert list(result.values()) == sorted(result.values(), reverse=True)

    @staticmethod
    def test_ratings_users_user_controversial():
        """Тест метода user_controversial() класса Ratings.Users"""
        users = Ratings.Users("data/movies.csv", "data/ratings.csv")
        
        # Тест для average
        result_avg = users.user_controversial('average')
        assert isinstance(result_avg, dict)
        assert list(result_avg.values()) == sorted(result_avg.values(), reverse=True)
        
        # Тест для median
        result_med = users.user_controversial('median')
        assert isinstance(result_med, dict)
        
        # Тест для неверного параметра
        try:
            users.user_controversial('invalid')
            assert False
        except ValueError:
            pass

    @staticmethod
    def test_ratings_users_user_top_variance():
        """Тест метода user_top_variance() класса Ratings.Users"""
        users = Ratings.Users("data/movies.csv", "data/ratings.csv")
        result = users.user_top_variance(5)
        
        assert isinstance(result, dict)
        assert len(result) == 5
        assert list(result.values()) == sorted(result.values(), reverse=True)

    @staticmethod
    def test_ratings_users_bonus_favorite_word():
        """Тест бонусного метода bonus_user_favorite_word() класса Ratings.Users"""
        users = Ratings.Users("data/movies.csv", "data/ratings.csv")
        result = users.bonus_user_favorite_word('love')
        
        assert isinstance(result, dict)
        assert list(result.values()) == sorted(result.values(), reverse=True)

#---------------------------------------------TEST_MOVIE-----------------------------------------------------------#

class Test_movies_my_data:
    """
    Класс для тестирования всех методов работы с фильмами и пользователями
    с использованием данных в памяти и проверкой конкретных значений
    """
    
    @pytest.fixture
    def ratings_data(self):
        """Фикстура с тестовыми данными для ratings.csv в памяти"""
        data = """userId,movieId,rating,timestamp
1,1,4.0,964982703
1,3,4.0,964981247
1,6,4.0,964982224
1,110,4.0,964982176
2,1,3.0,964982400
2,2,5.0,964981176
2,4,3.0,964982409
3,1,3.0,964982413
3,2,4.0,964981179
3,4,5.0,964982416
4,1,2.0,964982419
4,2,3.0,964981182
4,3,3.0,964982422
5,1,5.0,964982425
5,2,2.0,964981185
5,5,3.0,964982428
"""
        # Создаем временный файл в памяти
        with open('test_ratings.csv', 'w') as f:
            f.write(data)
        yield 'test_ratings.csv'
        # Удаляем временный файл после использования
        if os.path.exists('test_ratings.csv'):
            os.remove('test_ratings.csv')
    
    @pytest.fixture
    def movies_data(self):
        """Фикстура с тестовыми данными для movies.csv в памяти"""
        data = """movieId,title,genres
1,Toy Story (1995),Animation|Children
2,Jumanji (1995),Adventure|Children
3,Grumpier Old Men (1995),Comedy|Romance
4,Waiting to Exhale (1995),Comedy|Drama
5,Father of the Bride Part II (1995),Comedy
6,Heat (1995),Action|Crime
110,Braveheart (1995),Action|Drama|War
"""
        # Создаем временный файл в памяти
        with open('test_movies.csv', 'w') as f:
            f.write(data)
        yield 'test_movies.csv'
        # Удаляем временный файл после использования
        if os.path.exists('test_movies.csv'):
            os.remove('test_movies.csv')
    
    @pytest.fixture
    def ratings_instance(self, ratings_data, movies_data):
        """Фикстура для экземпляра Ratings"""
        return Ratings(movies_data, ratings_data)
    
    @pytest.fixture
    def movies_instance(self, movies_data):
        """Фикстура для экземпляра Movies"""
        return Movies(movies_data)
    
    @pytest.fixture
    def users_instance(self, ratings_data, movies_data):
        """Фикстура для экземпляра Users"""
        return Ratings.Users(movies_data, ratings_data)

    # Тесты для класса Movies
    def test_movies_dist_by_release(self, movies_instance):
        """Тест метода dist_by_release() класса Movies"""
        result = movies_instance.dist_by_release()
        assert isinstance(result, dict)
        assert result == {1995: 7} 
        
    def test_movies_dist_by_genres(self, movies_instance):
        """Тест метода dist_by_genres() класса Movies"""
        result = movies_instance.dist_by_genres()
        assert isinstance(result, dict)
        assert result['Comedy'] == 3
        assert result['Children'] == 2
        assert result['Action'] == 2
        
    def test_movies_bonus_single_genre(self, movies_instance):
        """Тест бонусного метода bonus_single_genre_movies() класса Movies"""
        result = movies_instance.bonus_single_genre_movies()
        
        assert isinstance(result, dict)
        assert 'Father of the Bride Part II (1995)' in result
        assert result['Father of the Bride Part II (1995)'] == 'Comedy'

    # Тесты для Ratings.Movies
    def test_ratings_movies_dist_by_year(self, ratings_instance):
        """Тест метода dist_by_year() класса Ratings.Movies"""
        result = ratings_instance.movies.dist_by_year()
        
        assert isinstance(result, dict)
        assert result == {1995: 7}  
        
    def test_ratings_movies_dist_by_rating(self, ratings_instance):
        """Тест метода dist_by_rating() класса Ratings.Movies"""
        result = ratings_instance.movies.dist_by_rating()
        
        assert isinstance(result, dict)
        assert result[4.0] == 5
        assert result[5.0] == 3
        
    def test_ratings_movies_top_by_num_of_ratings(self, ratings_instance):
        """Тест метода top_by_num_of_ratings() класса Ratings.Movies"""
        result = ratings_instance.movies.top_by_num_of_ratings(3)
        
        assert isinstance(result, dict)
        assert list(result.keys()) == ['Toy Story (1995)', 'Jumanji (1995)', 'Grumpier Old Men (1995)']
        assert list(result.values()) == [5, 4, 2] 
        
    def test_ratings_movies_top_by_ratings_avg(self, ratings_instance):
        """Тест метода top_by_ratings(average) класса Ratings.Movies"""
        result = ratings_instance.movies.top_by_ratings(3, 'average')
        
        assert isinstance(result, dict)
        assert 'Waiting to Exhale (1995)' in result
        assert result['Waiting to Exhale (1995)'] == 4.0
        
    def test_ratings_movies_top_controversial(self, ratings_instance):
        """Тест метода top_controversial() класса Ratings.Movies"""
        result = ratings_instance.movies.top_controversial(2)
        
        assert isinstance(result, dict)
        assert 'Jumanji (1995)' in result
        assert result['Jumanji (1995)'] == pytest.approx(1.25, 0.01)
        
    def test_ratings_movies_bonus_few_ratings(self, ratings_instance):
        """Тест бонусного метода bonus_movies_with_few_ratings() класса Ratings.Movies"""
        result = ratings_instance.movies.bonus_movies_with_few_ratings(2)
        
        assert isinstance(result, dict)
        assert 'Heat (1995)' in result
        assert result['Heat (1995)'] == 1

    # Тесты для Ratings.Users
    def test_ratings_users_user_like(self, users_instance):
        """Тест метода user_like() класса Ratings.Users"""
        result = users_instance.user_like()
        
        assert isinstance(result, dict)
        assert result == {1: 4, 2: 3, 3: 3, 4: 3, 5: 3}
        
    def test_ratings_users_user_controversial_avg(self, users_instance):
        """Тест метода user_controversial(average) класса Ratings.Users"""
        result = users_instance.user_controversial('average')
        
        assert isinstance(result, dict)
        assert result[1] == 4.0
        assert result[3] == 4.0
        
    def test_ratings_users_user_top_variance(self, users_instance):
        """Тест метода user_top_variance() класса Ratings.Users"""
        result = users_instance.user_top_variance(2)
        
        assert isinstance(result, dict)
        assert 5 in result
        assert result[5] == pytest.approx(1.55, 0.01)
        
    def test_ratings_users_bonus_favorite_word(self, users_instance):
        """Тест бонусного метода bonus_user_favorite_word() класса Ratings.Users"""
        result = users_instance.bonus_user_favorite_word('Story')
        
        assert isinstance(result, dict)
        assert result == {1: 1, 2: 1, 3: 1, 4: 1, 5: 1}
        
#--------------------------------------------TEST_TAGS----------------------------------------------------------------#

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
        
#---------------------------------------------------TEST_LINGS--------------------------------------------------------#

class Test_Links:
    @pytest.fixture
    def links_csv_data(self):
        """Возвращает тестовые данные для links.csv в виде строки"""
        return """movieId,imdbId,tmdbId
1,0114709,862
2,0113497,8844
3,0113228,8984
4,0114885,9091
5,0113041,9327
6,0113277,949
7,0114319,11868
8,0114574,9587
9,0114576,9591
10,0113189,710
"""

    @pytest.fixture
    def links_instance(self, monkeypatch):
        test_data = [
            "movieId,imdbId,tmdbId\n",
            "1,0114709,862\n",
            "2,0113497,8844\n",
            "3,0113228,8984\n",
            "4,0114885,9091\n",
            "5,0113041,9327\n",
            "6,0113277,949\n",
            "7,0114319,11868\n",
            "8,0114574,9587\n",
            "9,0114576,9591\n",
            "10,0113189,710\n"
        ]
        
        class MockFile:
            def __init__(self, *args, **kwargs):
                self.lines = test_data
                self.pos = 0
            
            def readline(self):
                if self.pos >= len(self.lines):
                    return ""
                line = self.lines[self.pos]
                self.pos += 1
                return line
            
            def __iter__(self):
                return iter(self.lines)
        
        def mock_open(*args, **kwargs):
            return MockFile()
        
        monkeypatch.setattr('builtins.open', mock_open)
        return Links('dummy.csv')

    def test_fill_list(self, links_instance):
        """Тест метода fill_list()"""
        result = links_instance.fill_list()
        assert isinstance(result, list)
        assert len(result) == 10
        assert all(isinstance(x, str) for x in result)
        assert result == ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10']

    def test_money_to_int(self, links_instance):
        """Тест метода money_to_int()"""
        assert links_instance.money_to_int("$1,000,000") == 1000000
        assert links_instance.money_to_int("500,000") == 500000
        assert links_instance.money_to_int("") == 0
        assert links_instance.money_to_int(None) == 0
        with pytest.raises(ValueError):
            links_instance.money_to_int("invalid")

    def test_time_to_int(self, links_instance):
        """Тест метода time_to_int()"""
        assert links_instance.time_to_int("1 hour 30 minutes") == 90
        assert links_instance.time_to_int("2 hours 15 minutes") == 135
        assert links_instance.time_to_int("45 minutes") == 45
        with pytest.raises(ValueError):
            links_instance.time_to_int("invalid")

    def test_get_imdb(self, links_instance, mocker):
        """Тест метода get_imdb()"""
        # Мокаем содержимое файла, которое будет читаться в get_imdb
        mock_data = [
            [1, "Movie 1", "Director 1", "$100", "$200", "1 hour 30 mins"],
            [2, "Movie 2", "Director 2", "$200", "$300", "2 hours"]
        ]
        mocker.patch.object(links_instance, '_load_imdb_data', return_value=mock_data)
        
        list_of_movies = ['1', '2']
        list_of_fields = ['title', 'director', 'runtime']
        
        result = links_instance.get_imdb(list_of_movies, list_of_fields)
        
        assert isinstance(result, list)
        assert len(result) == 2
        assert all(isinstance(x, list) for x in result)
        assert sorted(result, key=lambda x: x[0], reverse=True) == result  # Проверка сортировки

    def test_top_directors(self, links_instance, mocker):
        """Тест метода top_directors()"""
        mock_data = [
            [1, "Director A"],
            [2, "Director B"],
            [3, "Director A"],
            [4, "Director C"],
            [5, "Director A"]
        ]
        mocker.patch.object(links_instance, 'get_imdb', return_value=mock_data)
        
        result = links_instance.top_directors(2)
        
        assert isinstance(result, dict)
        assert len(result) == 2
        assert result == {"Director A": 3, "Director B": 1}

    def test_most_expensive(self, links_instance, mocker):
        """Тест метода most_expensive()"""
        mock_data = [
            [1, "Movie A", "$100,000,000"],
            [2, "Movie B", "$50,000,000"],
            [3, "Movie C", "$150,000,000"]
        ]
        mocker.patch.object(links_instance, 'get_imdb', return_value=mock_data)
        
        result = links_instance.most_expensive(2)
        
        assert isinstance(result, dict)
        assert len(result) == 2
        assert list(result.keys()) == ["Movie C", "Movie A"]
        assert result["Movie C"] == 150000000
        assert result["Movie A"] == 100000000

    def test_most_profitable(self, links_instance, mocker):
        """Тест метода most_profitable()"""
        mock_data = [
            [1, "Movie A", "$100", "$300"],  # profit $200
            [2, "Movie B", "$50", "$75"],    # profit $25
            [3, "Movie C", "$150", "$200"]   # profit $50
        ]
        mocker.patch.object(links_instance, 'get_imdb', return_value=mock_data)
        
        result = links_instance.most_profitable(2)
        
        assert isinstance(result, dict)
        assert len(result) == 2
        assert list(result.keys()) == ["Movie A", "Movie C"]
        assert result["Movie A"] == 200
        assert result["Movie C"] == 50

    def test_longest(self, links_instance, mocker):
        """Тест метода longest()"""
        mock_data = [
            [1, "Movie A", "2 hours"],      # 120 mins
            [2, "Movie B", "1 hour 30 mins"], # 90 mins
            [3, "Movie C", "3 hours"]       # 180 mins
        ]
        mocker.patch.object(links_instance, 'get_imdb', return_value=mock_data)
        
        result = links_instance.longest(2)
        
        assert isinstance(result, dict)
        assert len(result) == 2
        assert list(result.keys()) == ["Movie C", "Movie A"]
        assert result["Movie C"] == 180
        assert result["Movie A"] == 120

    def test_top_cost_per_minute(self, links_instance, mocker):
        """Тест метода top_cost_per_minute()"""
        mock_data = [
            [1, "Movie A", "$120", "2 hours"],    # $1 per min (120/120)
            [2, "Movie B", "$90", "1 hour 30 mins"], # $1 per min (90/90)
            [3, "Movie C", "$180", "1 hour"]      # $3 per min (180/60)
        ]
        mocker.patch.object(links_instance, 'get_imdb', return_value=mock_data)
        
        result = links_instance.top_cost_per_minute(2)
        
        assert isinstance(result, dict)
        assert len(result) == 2
        assert list(result.keys()) == ["Movie C", "Movie A"]
        assert result["Movie C"] == 3.0
        assert result["Movie A"] == 1.0

    def test_bonus_longest_by_dirs(self, links_instance, mocker):
        """Тест метода bonus_longest_by_dirs()"""
        mock_data = [
            [1, "Director A", "2 hours"],   # 120 mins
            [2, "Director B", "1 hour"],    # 60 mins
            [3, "Director A", "1 hour"],    # 60 mins (avg 90)
            [4, "Director C", "3 hours"]    # 180 mins
        ]
        mocker.patch.object(links_instance, 'get_imdb', return_value=mock_data)
        
        result = links_instance.bonus_longest_by_dirs(2)
        
        assert isinstance(result, dict)
        assert len(result) == 2
        assert list(result.keys()) == ["Director C", "Director A"]
        assert result["Director C"] == 180
        assert result["Director A"] == 90
            
    def test_parse(self):
        link = Links("data/links.csv")
        result = link.get_imdb([1, 19, 44], ["movieId", "Title", "Director"])

        assert isinstance(result, list)
        assert result == sorted(result, key=lambda x: x[0], reverse=True)
        assert result[0][0] > result[1][0]
        assert result[1][0] > result[2][0]
        for i in range (0, 2):
            assert isinstance(result[i], list)
            assert isinstance(result[i][0], int)
            assert isinstance(result[i][1], str)
            assert isinstance(result[i][2], str)

        assert result[0][0] == 44
        assert result[0][1] == 'Mortal Kombat'
        assert result[0][2] == 'Paul W.S. Anderson'
        assert result[1][0] == 19
        assert result[1][1] == 'Ace Ventura: When Nature Calls'
        assert result[1][2] == 'Steve Oedekerk'
        assert result[2][0] == 1
        assert result[2][1] == 'Toy Story'
        assert result[2][2] == 'John Lasseter'

    def test_topdir(self):
        link = Links("data/links.csv")
        result = link.top_directors(5)
        awaited_result = {'Martin Scorsese': 2, 'Stanley Tong': 1, 'Mel Gibson': 1, 'Robert Leacock': 1, 'Brian Henson': 1}

        assert isinstance(result, dict) # Test for output type
        assert result == awaited_result # Test for hardcoded results
        assert result == dict(sorted(result.items(), key=lambda x: x[1], reverse=True)) # Test for sorting order
    
    def test_exp(self): # TO DO: ordered by values descending
        link = Links("data/links.csv")
        result = link.most_expensive(5)
        awaited_result = {'Cutthroat Island': 98000000, 'Braveheart': 72000000, 'Money Train': 68000000, 'Jumanji': 65000000, 'The American President': 62000000}

        assert isinstance(result, dict) # Test for output type
        assert result == awaited_result # Test for hardcoded results
        assert result == dict(sorted(result.items(), key=lambda x: x[1], reverse=True)) # Test for sorting order

    def test_profit(self): # output type is dict, check type inside dict(), ordered by values descending, plus some hardcoded answer check
        link = Links("data/links.csv")
        result = link.most_profitable(5)
        awaited_result = {'Toy Story': 364436586, 'Se7en': 295981827, 'GoldenEye': 292194034, 'Pocahontas': 291079773, 'Babe': 224134910}

        assert isinstance(result, dict) # Test for output type
        assert result == awaited_result # Test for hardcoded results
        assert result == dict(sorted(result.items(), key=lambda x: x[1], reverse=True)) # Test for sorting order

    def test_long(self): # output type is dict, check type inside dict(), ordered by values descending, plus some hardcoded answer check
        link = Links("data/links.csv")
        result = link.longest(5)
        awaited_result = {'Nixon': 192, 'Braveheart': 178, 'Casino': 178, 'Les Misérables': 175, 'Heat': 170}

        assert isinstance(result, dict) # Test for output type
        assert result == awaited_result # Test for hardcoded results
        assert result == dict(sorted(result.items(), key=lambda x: x[1], reverse=True)) # Test for sorting order

    def test_topcost(self): # output type is dict, check type inside dict(), ordered by values descending, plus some hardcoded answer check
        link = Links("data/links.csv")
        result = link.top_cost_per_minute(5)
        awaited_result = {'Cutthroat Island': 790322.58, 'Pocahontas': 679012.35, 'Jumanji': 625000.0, 'Money Train': 618181.82, 'Fair Game': 549450.55}

        assert isinstance(result, dict) # Test for output type
        assert result == awaited_result # Test for hardcoded results
        assert result == dict(sorted(result.items(), key=lambda x: x[1], reverse=True)) # Test for sorting order

    def test_longdirs(self):
        link = Links("data/links.csv")
        result = link.bonus_longest_by_dirs(5)
        awaited_result = {'Oliver Stone': 192, 'Mel Gibson': 178, 'Claude Lelouch': 175, 'Michael Mann': 170, 'Martin Scorsese': 146}

        assert isinstance(result, dict) # Test for output type
        assert result == awaited_result # Test for hardcoded results
        assert result == dict(sorted(result.items(), key=lambda x: x[1], reverse=True)) # Test for sorting order


#---------------------------------------------------------------------------------------------------------#

def handle_exception(exc_type, exc_value, exc_tracebook):
    print(f'ОШИБОЧКА!!!!{exc_type} {exc_value}')

if __name__ == '__main__':    
    main()
    pytest.main([__file__, "-v"])