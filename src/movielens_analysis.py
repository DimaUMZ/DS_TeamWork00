#!/usr/bin/env python3
import os, sys, urllib, requests, json, collections, functools, datetime, re
import pytest
from bs4 import BeautifulSoup

    
    
class Ratings:
    """
    Анализирует данные из ratings.csv и предоставляет методы для работы с рейтингами фильмов.
    
    Attributes:
        path_to_the_file (str): Путь к файлу с данными
        movies (Ratings.Movies): Вложенный класс для работы с данными о фильмах
    """
    def __init__(self, path_to_the_file = None):
        """
        Инициализирует объект Ratings.
        
        Args:
            path_to_the_file (str, optional): Путь к файлу с данными. По умолчанию None.
        """
        self.path_to_the_file = path_to_the_file 
        self.movies = self.Movies(self.path_to_the_file) 
        
    class Movies:  
        """
        Вложенный класс для работы с данными о фильмах и рейтингах.
        
        Attributes:
            path_to_the_file (str): Путь к файлу с данными
            moovies_dict (dict): Словарь с данными о фильмах
            ratings_dict (defaultdict): Словарь с рейтингами пользователей
        """
        def __init__(self, path_to_the_file = None):
            """
            Инициализирует объект Movies.
            
            Args:
                path_to_the_file (str, optional): Путь к файлу с данными. По умолчанию None.
            """
            self.path_to_the_file = path_to_the_file
            self.moovies_dict = {}
            self.ratings_dict = collections.defaultdict(list)   # otli4ie avtomaticheskoe sozdanie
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
                path_file = self.path_to_the_file if self.path_to_the_file is not None else "data/movies.csv"
                
                if not os.path.isfile(path_file):
                    raise FileNotFoundError(f'не найден файл: {path_file}')
                
                with open(path_file, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    has_header = (first_line == 'movieId,title,genres') # присвоение бултайпа
                    
                    if has_header:     # проверям бул тайп, и если есть хедер то продолжаем с того места где остановились, а если нет, то перемещаем указатель в начало чтения файла построчно
                        pass
                    else:
                        f.seek(0)
                        
                    for line in f:
                        line_f = line.strip().split(',')
                        if len(line_f) != 3:
                            raise ValueError(f'WARNING! need 3 values')    
                        try:         
                            movie_id = int(line_f[0])
                        except ValueError:
                            print(f"WARNING!")
                            raise
                        title = line_f[1].strip('"')
                        genres = line_f[2].split('|')
                        
                        year_match = re.search(r'\((\d{4})\)', title)
                        year = year_match.group(1) if year_match else None
                        
                        self.moovies_dict[movie_id] = {
                            'title': {title:year},
                            'genres': genres
                        }
            except Exception as e:
                print(f'Error: {e}')
                raise
    
        @functools.cached_property
        def cached_movies_data(self):
            """
            Возвращает кэшированную версию moovies_dict.
            
            Returns:
                dict: Копия moovies_dict
            """
            return dict(self.moovies_dict)          # defaultdict мутабельный(изменьчивый)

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
                path_file = self.path_to_the_file if self.path_to_the_file is not None else "data/ratings.csv"
                if not os.path.isfile(path_file):
                    raise FileNotFoundError(f"WARNING! not found {path_file}")
                with open(path_file, 'r', encoding="utf-8") as f:
                    first_line = f.readline().strip().split(",")
                    has_header = (first_line == 'userId,movieId,rating,timestamp') 
                
                    if has_header:     # проверям бул тайп, и если есть хедер то продолжаем с того места где остановились, а если нет, то перемещаем указатель в начало чтения файла построчно
                        pass
                    else:
                        f.seek(0)
                        
                    for line in f:
                        line_f = line.strip().split(',')
                        
                        if len(line_f) != 4:
                            print(f"WARNING! values is file")
                            raise 
                        
                        try:
                            userid = int(line_f[0])
                            movieid = int(line_f[1])                        
                            ratings = float(line_f[2])                        
                            timestamp = int(line_f[3])
                        except ValueError:
                            raise 
                        
                        self.ratings_dict[userid].append({
                                'movie_id': movieid,
                                'rating': ratings,
                                'timestamp': timestamp
                            })
                          
                            
            except Exception as e:
                print(f'WARNING! {e}')
                raise   
            
#-------------------------------------------------------------------------------------------------------#            
            
        @functools.cached_property
        def cached_ratings_data(self):
            """
            Возвращает кэшированную версию ratings_dict.
            
            Returns:
                dict: Копия ratings_dict
            """
            return dict(self.ratings_dict)  # defaultdict мутабельный     
            
#---------------------------------------------------------------------------------------------------#            
     
        def dist_by_year(self) -> dict:
            """
            Возвращает распределение фильмов по годам выпуска.
            
            Returns:
                dict: {год: количество_фильмов}, отсортированный по годам по убыванию
            """
            ratings_by_year = collections.defaultdict(int)
            try:
                for key, value in self.moovies_dict.items():  
                    year = list(value['title'].values())[0]        
                    if year in ratings_by_year:
                        ratings_by_year[year] += 1                    
                return dict(sorted(ratings_by_year.items(), reverse=True))
            except Exception as e:
                print(f"WARNING: {e}")
                raise

#-------------------------------------------------------------------------------------------------#
        
        def dist_by_rating(self):
            """
            Возвращает распределение рейтингов.
            
            Returns:
                dict: {рейтинг: количество_оценок}, отсортированный по рейтингам по возрастанию
            """
            ratings_distribution = collections.defaultdict(int)
            
            for usr in self.ratings_dict.values():
                for rat in usr:
                    ratings_distribution[rat['rating']] += 1
            return dict(sorted(ratings_distribution.items()))
        
#-----------------------------------------------------------------------------------------------------------------------#        
        @functools.lru_cache(maxsize=64)        # kesha na 64b
        def top_by_num_of_ratings(self, n) -> dict:
            """
            Возвращает топ-n фильмов по количеству оценок.
            
            Args:
                n (int): Количество фильмов для возврата
                
            Returns:
                dict: {название_фильма, количество_оценок}, отсортированный по убыванию количества
            """
            first_top_movies = collections.defaultdict(int)
            for usr in self.ratings_dict.values():
                for i in usr:
                    movie_id = i['movie_id']
                    if movie_id in self.moovies_dict:
                        title = list(self.moovies_dict[movie_id]['title'].keys())[0]
                        first_top_movies[title] += 1
            
            top_movies = sorted(first_top_movies.items(), 
                                key=lambda item: item[1],    # второй день вроде, делим словарь на ключ и значение и сортируем по ключу сортеда через лямбду передавая в нее значение по индексу
                                reverse=True)[:n]                                      
            
            return dict(top_movies)
  
#----------------------------------------------------------------------------------------------------------------------#  
        def _get_dict_for_two_func(self) -> dict:
            """
            Внутренний метод для создания словаря рейтингов фильмов.
            
            Returns:
                dict: {movie_id: [rating1, rating2, ...]}
            """
            dict_rating_movies = collections.defaultdict(list)                       # ебанутая хуйня,я с ума сойду с этими словарями...
            for userid in self.ratings_dict:
                for list_f in userid:
                    id = list_f['movie_id']
                    ratings = list_f['rating']
                    dict_rating_movies[id].append(ratings)
            return dict_rating_movies
#---------------------------------------------------------------------------------------------------------------------------------------#        
        def top_by_ratings(self, n, metric='average') -> dict:                         # metric изменяем?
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
            dict_rating_movies = self._get_dict_for_two_func()                    
            movie_scores = {}
            for movie_id, ratings in dict_rating_movies.items():
                if movie_id in self.moovies_dict:                                      # Проверяем, есть ли фильм в нашей базе
                    title = list(self.moovies_dict[movie_id]['title'].keys())[0]
                    if metric == 'average':                                            # средняя оценка
                        score = sum(ratings) / len(ratings)
                    elif metric == 'median':                                           # медиана если колиество четное и не четное
                        sorted_ratings = sorted(ratings)
                        length = len(sorted_ratings)
                        if length % 2 == 1:
                            score = sorted_ratings[length // 2]
                        else:
                            score = (sorted_ratings[length // 2 - 1] + sorted_ratings[length // 2]) / 2
                    else:
                        raise ValueError("атрибут 'average' или 'median'")
                    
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
        """
        In this class, three methods should work. 
        The 1st returns the distribution of users by the number of ratings made by them.
        The 2nd returns the distribution of users by average or median ratings made by them.
        The 3rd returns top-n users with the biggest variance of their ratings.
     Inherit from the class Movies. Several methods are similar to the methods from it.
        """
        def __init__(self, path_to_the_file = None):
            super().__init__(path_to_the_file = None)
#-------------------------------------------------------------------------------------------------------#         
        def user_like(self):
            """
            Возвращает количество оценок, оставленных каждым пользователем,
            отсортированное по убыванию количества.
            
            Returns:
                dict: {user_id: количество_оценок}, отсортированный по убыванию
                Пример: {123: 50, 456: 32, 789: 12}
            """
            user_count_like = collections.defaultdict(int)
            for user_id in self.ratings_dict.keys():
                user_count_like[user_id] += len(self.ratings_dict[user_id])
        
            sort_user_count_like = dict(sorted(
                user_count_like.items(), 
                key=lambda item: item[1], 
                reverse=True
                ))
            return sort_user_count_like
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
            user_dict = collections.defaultdict(float)
            for usr_id, line_list in self.ratings_dict.items():
                if not line_list:
                    continue
                ratings = [r['rating'] for r in line_list]
                if metric == 'average':                                      
                    score = sum(ratings) / len(ratings)
                elif metric == 'median':                                     
                    sorted_ratings = sorted(ratings)
                    length = len(sorted_ratings)
                    if length % 2 == 1:
                        score = sorted_ratings[length // 2]
                    else:
                        score = (sorted_ratings[length // 2 - 1] + sorted_ratings[length // 2]) / 2                        
                else:
                    raise ValueError("атрибут 'average' или 'median'")
                user_dict[usr_id] = round(score, 2)
                
            user_dict_sort = dict(sorted(
                user_dict.items(),
                key=lambda item: item[1], 
                reverse=True))
            
            return user_dict_sort
                        
                    
                    
                
    

class Tags:
    """
    Analyzing data from tags.csv
    """
    def __init__(self, path_to_the_file):
        """
        Put here any fields that you think you will need.
        """
    def most_words(self, n):
        """
        The method returns top-n tags with most words inside. It is a dict 
 where the keys are tags and the values are the number of words inside the tag.
 Drop the duplicates. Sort it by numbers descendingly.
        """
        return big_tags

    def longest(self, n):
        """
        The method returns top-n longest tags in terms of the number of characters.
        It is a list of the tags. Drop the duplicates. Sort it by numbers descendingly.
        """
        return big_tags

    def most_words_and_longest(self, n):
        """
        The method returns the intersection between top-n tags with most words inside and 
        top-n longest tags in terms of the number of characters.
        Drop the duplicates. It is a list of the tags.
        """
        return big_tags
        
    def most_popular(self, n):
        """
        The method returns the most popular tags. 
        It is a dict where the keys are tags and the values are the counts.
        Drop the duplicates. Sort it by counts descendingly.
        """
        return popular_tags
        
    def tags_with(self, word):
        """
        The method returns all unique tags that include the word given as the argument.
        Drop the duplicates. It is a list of the tags. Sort it by tag names alphabetically.
        """
        return tags_with_word
    
    
class Links:
    """
    Analyzing data from links.csv
    """
    def __init__(self, path_to_the_file):
        """
        Put here any fields that you think you will need.
        """
    
    def get_imdb(list_of_movies, list_of_fields):
        """
The method returns a list of lists [movieId, field1, field2, field3, ...] for the list of movies given as the argument (movieId).
        For example, [movieId, Director, Budget, Cumulative Worldwide Gross, Runtime].
        The values should be parsed from the IMDB webpages of the movies.
     Sort it by movieId descendingly.
        """
        return imdb_info
        
    def top_directors(self, n):
        """
        The method returns a dict with top-n directors where the keys are directors and 
        the values are numbers of movies created by them. Sort it by numbers descendingly.
        """
        return directors
        
    def most_expensive(self, n):
        """
        The method returns a dict with top-n movies where the keys are movie titles and
        the values are their budgets. Sort it by budgets descendingly.
        """
        return budgets
        
    def most_profitable(self, n):
        """
        The method returns a dict with top-n movies where the keys are movie titles and
        the values are the difference between cumulative worldwide gross and budget.
     Sort it by the difference descendingly.
        """
        return profits
        
    def longest(self, n):
        """
        The method returns a dict with top-n movies where the keys are movie titles and
        the values are their runtime. If there are more than one version – choose any.
     Sort it by runtime descendingly.
        """
        return runtimes
        
    def top_cost_per_minute(self, n):
        """
        The method returns a dict with top-n movies where the keys are movie titles and
the values are the budgets divided by their runtime. The budgets can be in different currencies – do not pay attention to it. 
     The values should be rounded to 2 decimals. Sort it by the division descendingly.
        """
        return costs
    

def main():
    ratings = Ratings("data/movies.csv")  # загружаем данные
    movies = Ratings.Movies(ratings.movies_dict)  # передаём данные
    
if __name__ == '__main__':
    main()
