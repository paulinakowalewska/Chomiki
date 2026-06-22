from  psychopy import visual, core, event, gui
import random
import csv
import yaml
import os
import statistics
from datetime import datetime

def load_config(file_name="config.yaml"):
    with open(file_name, encoding="utf-8") as yaml_file:
        config = yaml.safe_load(yaml_file)
    return config

config = load_config()

#USTAWIENIA

STIM_DURATION = config["parametry"]["stimulus_duration"]
RESPONSE_WINDOW = config["parametry"]["response_window"]
FEEDBACK_DURATION = config["parametry"]["feedback_duration"]

TRAINING_TRIALS = config["bloki"]["training_trials"]
EXPERIMENTAL_TRIALS = config["bloki"]["experimental_trials"]

GO_RATIO = config["proporcje"]["go_ratio"]
NOGO_RATIO = config["proporcje"]["nogo_ratio"]

DATA_DIR = config["katalogi"]["data_dir"]

APPLE_DIR = config["katalogi"]["apple_dir"]
SOCIAL_DIR = config["katalogi"]["social_dir"]

MAX_CONSECUTIVE_NOGO = config["proporcje"]["max_consecutive_nogo"]

APPLE_APPS = config["kontrolne"]["go_stimuli"]

CONTROL_NOGO = config["kontrolne"]["nogo_stimuli"][0]

SOCIAL_APPS = config["eksperymentalne"]["nogo_stimuli"]

#OKIENKO DO POBIERANIA DANYCH

myDlg = gui.Dlg(title="GO/NO-GO TEST")
myDlg.addText('Dane uczestnika badania:')
myDlg.addField('ID:')
myDlg.addField('WIEK:')
myDlg.addField('PŁEĆ:', choices=["Kobieta", "Mężczyzna", "Inne"])
myDlg.addField('CZAS PRZED EKRANEM:')
ok_data = myDlg.show()
if not myDlg.OK:
    core.quit()

#PLIKI DATA
os.makedirs(DATA_DIR, exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

participant_id = ok_data[0]
wiek = ok_data[1]
plec = ok_data[2]
czasprzedekranem = ok_data[3]

filename = os.path.join(
    DATA_DIR,
    f"{participant_id}_{timestamp}.csv"
)

csv_file = open(filename, 'w', newline='', encoding='utf-8')
writer = csv.writer(csv_file)
writer.writerow([
    "ID",
    "WIEK",
    "PŁEĆ",
    "CZAS PRZED EKRANEM",
    "BLOCK",
    "TRIAL",
    "STIMULUS",
    "TRIAL_TYPE",
    "RESPONSE",
    "CORRECT",
    "RT",
    "OMISSION_ERROR",
    "COMMISSION_ERROR"
])

# WINDOW
win = visual.Window(
    fullscr=config["okno"]["fullscreen"],
    color=config["okno"]["background_color"],
    units="pix",
)

added_info = visual.TextStim(
    win,
    pos=(0, 0),
    color=config["okno"]["text_color"],
    units="pix",
)

img1 = visual.ImageStim(
    win,
    image='instrukcje/instrukcja1.PNG',
    size=[1710, 1107],
    units='pix'
)

img2 = visual.ImageStim(
    win,
    image='instrukcje/instrukcja2.PNG',
    size=[1710, 1107],
    units='pix'
)

fixation = visual.TextStim(
    win,
    pos=[0, 0],
    text='+',
    color=config["okno"]["text_color"],
    units='pix',
)

feedback = visual.TextStim(
    win,
    pos=[0, 0],
    text=config["feedback"]["error_symbol"],
    color=config["feedback"]["error_color"],
    units='pix',
)

#FUNKCJE POMOCNICZE

def show_instruction(image_stim):
    image_stim.draw()
    win.flip()

    event.waitKeys(keyList=["space"])

def show_message(text):
    added_info.text = text
    added_info.draw()
    win.flip()

    event.waitKeys(keyList=["space"])

def accuracy(results):
    if len(results) == 0:
        return 0
    return sum(results) / len(results)

def show_fixation():
    fixation.draw()
    win.flip()
    core.wait(0.5)

def show_error():
    feedback.draw()
    win.flip()
    core.wait(FEEDBACK_DURATION)

# TRIALS
def generate_trials(
        total_trials,
        go_stimuli,
        nogo_stimuli
):
    n_go = int(total_trials * GO_RATIO)
    n_nogo = total_trials - n_go

    trial_types = (
        ["GO"] * n_go + ["NOGO"] * n_nogo
    )

    valid = False
    while not valid:
        random.shuffle(trial_types)
        valid = True
        count = 0

        for t in trial_types:
            if t == "NOGO":
                count+= 1

                if count > MAX_CONSECUTIVE_NOGO:
                    valid = False
                    break
            else:
                count = 0
    trials = []

    for t in trial_types:
        if t == "GO":
            stim = random.choice(go_stimuli)
        else:
            stim = random.choice(nogo_stimuli)

        trials.append({
            "type": t,
            "stimulus": stim,
        })
    return trials

# RUN BLOCK
def run_block(
        block_name,
        total_trials,
        go_stimuli,
        nogo_stimuli,
        training=False
):
    trials = generate_trials(
        total_trials,
        go_stimuli,
        nogo_stimuli
    )
    correctness = []

    rt_list = []

    for trial_num, trial in enumerate(trials, start=1):
        show_fixation()

        image = visual.ImageStim(
            win,
            image=trial["stimulus"],
            units='pix',
        )

        clock = core.Clock()
        event.clearEvents()
        image.draw()
        win.flip()

        clock.reset()

        keys = event.waitKeys(
            maxWait=RESPONSE_WINDOW,
            keyList=["space"],
            timeStamped=clock
        )
        win.flip()

        response = ""
        rt = ""

        omission_error = 0
        commission_error = 0

        correct = 0

        if keys:
            response = keys[0][0]
            rt = round(keys[0][1], 4)

        if trial["type"] == ("GO"):
            if response == "space":
                correct = 1
                rt_list.append(rt)
            else:
                omission_error = 1
                show_error()

        else:
            if response == "space":
                commission_error = 1
                show_error()
            else:
                correct = 1

        correctness.append(correct)

        writer.writerow([
            participant_id,
            wiek,
            plec,
            czasprzedekranem,
            block_name,
            trial_num,
            os.path.basename(trial["stimulus"]),
            trial["type"],
            response,
            correct,
            rt,
            omission_error,
            commission_error
        ])
        csv_file.flush()

    acc = accuracy(correctness)

    return acc, rt_list

# KATALOGI - BODŻCE

control_go = [
    os.path.join(
        APPLE_DIR,
        stim
    )
    for stim in config["kontrolne"]["go_stimuli"]
]

control_nogo = [
    os.path.join(
        APPLE_DIR,
        stim
    )
    for stim in config["kontrolne"]["nogo_stimuli"]
]

experimental_go = [
    os.path.join(
        APPLE_DIR,
        stim
    )
    for stim in config["eksperymentalne"]["go_stimuli"]
]

experimental_nogo = [
    os.path.join(
        SOCIAL_DIR,
        stim
    )
    for stim in config["eksperymentalne"]["nogo_stimuli"]
]

#INTRO
show_message("Naciśnij SPACJĘ, aby rozpocząć badanie.")

#INSTRUKCJA 1
show_instruction(img1)

#TRENING PRÓBY KONTROLNEJ
training_passed = False

while not training_passed:
    show_message("Sesja treningowa (kontrolna).\n\n"
                 "Naciśnij SPACJĘ gdy będziesz gotowy/a.")

    acc, _ = run_block(
        "control_training",
        TRAINING_TRIALS,
        control_go,
        control_nogo,
        training=True
    )
    if acc >= config["training"]["minimum_accuracy"]:
        training_passed = True
    else:
        show_message("Czy masz pewność, że rozumiesz zasady testu?\n\n"
                     "Wyświetlimy instrukcję ponownie, a następnie powtórzysz sesję treningową."
        )

#PRÓBA KONTROLNA
show_message("Próba kontrolna\n\n"
             "Skup uwagę na ekranie.\n\n"
             "Naciśnij SPACJĘ.")


control_acc, control_rt = run_block(
    "control_experimental",
    EXPERIMENTAL_TRIALS,
    control_go,
    control_nogo
)

#INSTRUKCJA 2
show_instruction(img2)

#TRENING PRÓBY EKSPERYMENTALNEJ
training_passed = False

while not training_passed:
    show_message("Sesja treningowa (eksperymentalna).\n\n"
                 "Naciśnij SPACJĘ."
    )
    acc, _ = run_block(
        "experimental_training",
        TRAINING_TRIALS,
        experimental_go,
        experimental_nogo,
        training=True
    )
    if acc >= config["training"]["minimum_accuracy"]:
        training_passed = True
    else:
        show_message("Czy masz pewność, że rozumiesz zasady testu?\n\n"
                     "Wyświetlimy instrukcję ponownie, a następnie powtórzysz sesję treningową."
        )

#PRÓBA EKSPERYMENTALNA
show_message("Próba eksperymentalna\n\n"
             "Skup uwagę na ekranie.\n\n"
             "Naciśnij SPACJĘ."
)

experimental_acc, experimental_rt = run_block(
    "experimental_block",
    EXPERIMENTAL_TRIALS,
    experimental_go,
    experimental_nogo,
)

#PODSUMOWANIE
control_rt_mean = (
    round(statistics.mean(control_rt), 4)
    if len(control_rt) > 0
    else 0
)

experimental_rt_mean = (
    round(statistics.mean(experimental_rt), 4)
    if len(experimental_rt) > 0
    else 0
)

show_message("DZIĘKUJEMY ZA UDZIAŁ W BADANIU.\n\n"
             "Naciśnij SPACJĘ aby zakończyć."
)

csv_file.close()
win.close()
core.quit()




if __name__ == "__main__":
    main()

