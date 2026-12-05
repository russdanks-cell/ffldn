# Festive Family Quiz (`/quiz`)

One self-contained page: `quiz/index.html`. Same link format and relay as the Live Board (`#j` phone, `#s` big screen, `#h` host). Uses the Smithers server relay when the address is set and answering, else ntfy.sh.

- 8 pairs on phones, 18 questions, 3 rounds. 100 points plus up to 50 for speed. Last question of each round is double. One joker per pair (stacks with double). Ties: closest number on Round 2 question 6.
- Big screen: open the `#s` link, press the "Tap to turn sound on" button once.
- Soundboard (host): the voices use the browser's speech, drumroll and applause are synthesised. To use real clips, add `quiz/sounds/attention.mp3`, `naughty.mp3`, `concentrate.mp3`, `looser.mp3`, `drumroll.mp3`, `applause.mp3`.
- Countdown tune: add `quiz/countdown-theme.mp3` (your own file), or load it on the big screen with "Load countdown MP3".
- Picture round: drawn scenes by default. To use photos add `quiz/img/tree.jpg`, `sprout.jpg`, `deer.jpg`, `pies.jpg`, `nap.jpg`, `jar.jpg`.
- No answer data is secret: the questions and answers are in the page. Fine for a family night.
