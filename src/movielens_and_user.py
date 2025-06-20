#!/usr/bin/env python3
import os, sys, urllib, requests, json, collections, functools, datetime, re
import pytest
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
                        parts = line.strip().split(',')
                        if len(parts) != 3:
                            print(f'Не верное количество данных в строке')
                            print(f'{parts}')                                      # OTLADKA
                            continue                                          # пропускаем, могут быть неточности в базе, из за этого обработку не фейлят, вообще это бы в лог засунуть
                            
                        try:
                            movie_id = int(parts[0])
                            title = parts[1].strip('"')
                            genres = parts[2].split('|')
                            
                            year_match = re.search(r'\((\d{4})\)', title)
                            year = int(year_match.group(1)) if year_match else None
                            
                            self.moovies_dict[movie_id] = {                  # поздно понял что придумал хреновую структуру, переделывать влом...
                                'title': {title: year},
                                'genres': genres
                            }
                        except ValueError:
                            raise ValueError(f'Некорректные данные в файле')
                            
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
                            print(f"parts")   # OTLADKA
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
                raise FileNotFoundError(f"Файл не найден: {self.movies_path}")
            
            with open(self.movies_path, "r", encoding="utf-8") as f:
                first_line = f.readline().strip()
                has_header = first_line == 'movieId,title,genres'
                
                if not has_header:
                    f.seek(0)
                    
                for line in f:                        
                    if count == flag:
                        break
                    count += 1
                    parts = line.strip().split(',')
                    if len(parts) != 3:
                        print(parts)
                        continue
                        
                    try:
                        movie_id = int(parts[0])
                        title = str(parts[1].strip('"'))
                        genres = str(parts[2].split('|'))
                        
                        year_match = re.search(r'\((\d{4})\)', title)
                        year = int(year_match.group(1)) if year_match else None
                        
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
    
                        
# class Test_ratings:
    

def main():
    sys.excepthook = handle_exception   # ловим все ошибки которые не обработали(малоли)
    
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
    
#-------------------------------------------------------------------------------------#    
    users = Ratings.Users("data/movies.csv", "data/ratings.csv")
    
    print("\nПользователи по количеству оценок:")
    print(users.user_like())
    
    print("\nПользователи по средней оценке:")
    print(users.user_controversial("average")) # median
    
    print("\nТоп пользователей с наибольшей разницей в рейтингах.")
    print(users.user_top_variance(5))    
    
    print(f"\n(бонус)Подсчитывает, сколько раз определенное слово встречается в названиях фильмов, оцененных каждым пользователем.")
    print(users.bonus_user_favorite_word())    # можно передать слово для поиска
    
#--------------------------------------------------------------------------#    
    movie = Movies("data/movies.csv")
    
    print("\nКоличество фильмов по годам:")
    print(movie.dist_by_release())
    
    print("\nКоличество жанров фильмов:")
    print(movie.dist_by_genres())
    
    print("\nТоп фильмов с наибольшим количеством жанров")
    print(movie.most_genres(5))
    
    print("\n(бонус)Фильмы в которых только 1 жанр")
    print(movie.bonus_single_genre_movies())   # их до**я вывожу только 5, можно передать аргумент в параметр метода

def handle_exception(exc_type, exc_value, exc_tracebook):
    print(f'ОШИБОЧКА!!!!{exc_type} {exc_value}')

if __name__ == '__main__':    
    main()
    # pytest.main([__file__, "-v"])