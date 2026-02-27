from typing import Generator
import requests, lichess.api, math, re
from datetime import datetime, timedelta
import pandas as pd

def send_simple_message(mail_api_url:str, key:str, sender:str, to:str, subject:str, text:str):
    """Send a text email.

    Args:
        mail_api_url (str): mail api.
        key (str): Key for the mail api.
        to (str): Receiving email adress.
        subject (str): Email subject.
        text (str): Email text.

    Returns:
        No returns.
    """
    requests.post(
        mail_api_url,
        auth=("api", key),
        data={"from": sender,
            "to": to,
            "subject": subject,
            "text": text})


def am_winner(game:dict, username:str) -> bool:
    """Determines who is the winner of a game.

    Args:
        game (dict): The game that was played.
        username (str): Username on Lichess.

    Returns:
        bool: Whether the user won. Returns False for draws.
    """
    if "winner" not in game.keys():
        return False  # draw
    winner = game['winner']
    return game['players'][winner]['user']['name'] == username


def am_white(game:dict, username:str) -> bool:
    """Determines if the user was white or black.

    Args:
        game (dict): The game that was played.
        username (str): Username on Lichess.

    Returns:
        bool: Whether the user was white or not.
    """
    if game['players']['white']['user']['name'] == username:
        return True
    else:
        return False



def progress_message(user:dict) -> str:
    """Creates a progress message.

    Args:
        user (dict): The user on Lichess.

    Returns:
        str: The massage about the progress of the user.
    """
    rating = user['perfs']['blitz']['rating']
    progress = user['perfs']['blitz']['prog']
    return f"Current rating: {rating}({progress})."


def yesterday_message(games:Generator[dict, None, None], username:str) -> str:
    """Creates a message about games played yesterday.

    Args:
        games (Generator): Object from Lichess API.
        username (str): Username on Lichess.

    Returns:
        str: The message about the games played yesterday.
    """
    yesterday = datetime.now() - timedelta(days=1)
    yesterday_dmj = (yesterday.day, yesterday.month, yesterday.year)

    wins, draws, losses = 0, 0, 0
    openings = []
    for game in games:
        time = game["createdAt"]
        time = datetime.fromtimestamp(time / 1000)
        if (time.day, time.month, time.year) != yesterday_dmj:
            continue

        is_draw = "winner" not in game.keys()
        won = am_winner(game, username)

        if won:
            wins += 1
            result_str = '(W), '
        elif is_draw:
            draws += 1
            result_str = '(D), '
        else:
            losses += 1
            result_str = '(L), '

        if 'opening' in game.keys():
            made_mistake, move_nr = opening_mistake(game, username)
            if made_mistake:
                analysis_string = f"opening mistake in move {move_nr}"
            else:
                analysis_string = f"no opening mistake"
            openings.append(f"{game['opening']['name']}{result_str}{analysis_string}")

    total = wins + draws + losses
    draw_part = f", drew {draws}" if draws else ""
    yesterday_played_string = f"Played {total} games yesterday, won {wins}{draw_part}, lost {losses}."
    nl = '\n'
    nlk = ',\n\n'
    mistakes = [opening for opening in openings if "move" in opening]
    no_mistakes = [opening for opening in openings if "move" not in opening]
    mistakes.sort(key=lambda s: list(map(int, re.findall(r'\d+', s)))[0])
    openings = mistakes + no_mistakes  # sort by earliest mistake first
    openings_string = f"Openings played:{nl}{nlk.join(openings)}"
    return f"{yesterday_played_string}\n\n{openings_string}"

def opening_mistake(game:dict, username:str) -> tuple[bool, int]:
    """Determines whether an opening mistake was made and in which move.

    Args:
        game (dict): Game dictionary from the Lichess API>

    Returns:
        tuple[bool, int]: Whether a mistake was made and in which move.
    """
    boolean = False
    for move_nr, eval in enumerate(game['analysis']):
        if move_nr == 16:  # threshold for openining theory.
            break
        elif move_nr % 2 == 0:  # Moves by white
            if am_white(game, username):
                if 'judgment' in eval.keys():
                    if eval['judgment']['name'] in ['Mistake', 'Blunder']:
                        boolean = True
                        break
        else:  # Moves by black
            if not am_white(game, username):
                if 'judgment' in eval.keys():
                    if eval['judgment']['name'] in ['Mistake', 'Blunder']:
                        boolean = True
                        break
    return boolean, int(math.ceil((move_nr / 2)) + 1) 

def opening_grades(games:Generator[dict, None, None], username:str) -> tuple[list, list]:
    """Goes throught analysed games and returns the played opening and a "grade", which is a metric for the accuracy of the played opening.

    Args:
        games (Generator[dict, None, None]): played games.
        username (str): Username on Lichess

    Returns:
        tuple[list, list]: played openings and corresponding grades.
    """
    all_openings = []
    grades = []
    for game in games:
        if 'opening' in game.keys():
            made_mistake, move_nr = opening_mistake(game, username)
            if made_mistake:
                analysis_string = f"opening mistake in move {move_nr}"
                grade = move_nr 
            else:
                analysis_string = f"no opening mistake"
                grade = 10
            grades.append(grade)
            all_openings.append(game['opening']['name'])
    return all_openings, grades
    
def grades_history(games:Generator[dict, None, None], username:str, min_played:int) -> str:
    """Go through games and write a report. Report only imperfect openings with a certain number of occurences.

    Args:
        games (Generator[dict, None, None]): played games
        username (str): username on Lichess
        min_played (int): minimum number of times that the opening has to be played in order to appear in report.

    Returns:
        str: Pandas dataframe in the form of a string.
    """
    openings, grades = opening_grades(games, username)
    df = pd.DataFrame(list(zip(openings, grades)), columns =['Opening', 'Grade'])
    dff = pd.DataFrame(df['Opening'].value_counts())
    means = []
    for opening in dff.index:
        means.append(df[df['Opening'] == opening].mean().values[0])
    dff['Grade'] = means
    dff = dff.rename(columns={"Opening":"Count"})
    dff.index.name = "Opening"
    dff = dff[(dff["Count"] >= min_played) & (dff["Grade"] < 10)]
    if dff.empty:
        return ""
    return dff.to_string()