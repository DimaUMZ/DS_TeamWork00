#!/usr/bin/env python3
import os, sys, urllib, requests, json, collections, functools, datetime, re
#import pytest
from bs4 import BeautifulSoup

    
    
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
            path_to_the_file (str, optional): Путь к файлу с данными. По умолчанию None.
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
        
        def _load_movies_data(self):
            """
            Загружает данные о фильмах из файла в moovies_dict.
            
            Формат данных:
                {movie_id: {'title': {title: year}, 'genres': [genre1, genre2, ...]}}
            
            Raises:
                FileNotFoundError: Если файл не найден
                ValueError: Если данные в файле некорректны
            """
            try:
                if not os.path.isfile(self.movies_path):
                    raise FileNotFoundError(f"Файл не найден: {self.movies_path}")
                
                with open(self.movies_path, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    has_header = first_line == 'movieId,title,genres'
                    
                    if not has_header:
                        f.seek(0)
                        
                    for line in f:
                        parts = line.strip().split(',')
                        if len(parts) != 3:
                            continue
                            
                        try:
                            movie_id = int(parts[0])
                            title = parts[1].strip('"')
                            genres = parts[2].split('|')
                            
                            year_match = re.search(r'\((\d{4})\)', title)
                            year = year_match.group(1) if year_match else None
                            
                            self.moovies_dict[movie_id] = {
                                'title': {title: year},
                                'genres': genres
                            }
                        except ValueError:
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

        def _load_ratings_data(self):
            """
            Загружает данные о рейтингах из файла в ratings_dict.
            
            Формат данных:
                {user_id: [{'movie_id': int, 'rating': float, 'timestamp': int}, ...]}
            
            Raises:
                FileNotFoundError: Если файл не найден
                ValueError: Если данные в файле некорректны
            """
            try:
                if not os.path.isfile(self.ratings_path):
                    raise FileNotFoundError(f"Файл не найден: {self.ratings_path}")
                
                with open(self.ratings_path, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    has_header = first_line == 'userId,movieId,rating,timestamp'
                    
                    if not has_header:
                        f.seek(0)
                        
                    for line in f:
                        parts = line.strip().split(',')
                        if len(parts) != 4:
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
                    title = list(self.moovies_dict[movie_id]['title'].keys())[0]   # что бы список не выводился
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
                        


def main():
    # Инициализация с указанием путей к файлам
    ratings = Ratings("data/movies.csv", "data/ratings.csv")
    
    # Примеры использования методов
    print("Распределение фильмов по годам:")
    print(ratings.movies.dist_by_year())
    
    print("\nТоп-5 фильмов по количеству оценок:")
    print(ratings.movies.top_by_num_of_ratings(5))
    
    print("\nТоп-5 фильмов по средней оценке:")
    print(ratings.movies.top_by_ratings(5, 'average'))
    
    print("\nТоп-5 самых противоречивых фильмов:")
    print(ratings.movies.top_controversial(5))
    
    # Анализ пользователей
    users = Ratings.Users("data/movies.csv", "data/ratings.csv")
    print("\nТоп-5 пользователей по количеству оценок:")
    print(dict(list(users.user_like().items())[:5]))
    
    print("\nТоп-5 пользователей по средней оценке:")
    print(dict(list(users.user_controversial('average').items())[:5]))

if __name__ == '__main__':
    main()