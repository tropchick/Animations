import {makeShow} from '../chess/cues';
import CUES from './cues.json';

export const PINOCCHIO = makeShow(
  {
    id: 'pinocchio',
    label: 'ШРЕК 3',
    footH: 604,
    footY: 610,
    badgeLeft: 'b',
    white: {name: 'ПРИНЦ', short: 'Принц', gen: 'Принца', avatar: 'prince'},
    black: {name: 'ПИНОККИО', short: 'Пиноккио', gen: 'Пиноккио', glyphs: '♚', avatars: ['pinocchio']},
    pieces: {Принц: '♔', Пиноккио: '♚', Поросёнок: '♘'},
    awards: [
      ['Игрок матча', 'Поросёнок ♘'],
      ['Лучший ход', '«Не знаю, где его нет»'],
      ['Худший ход', 'Выдать цель поездки'],
    ],
    finalLine: 'Нос выдержал допрос. Поросёнок — нет.',
    cover: {title: ['Где Шрек?'], sub: 'Пиноккио нельзя врать', hideVerdict: true},
  },
  CUES,
);
