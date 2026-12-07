import {Show} from './chess/cues';
import {SLOBODY} from './slobody/show';
import {KNIGA} from './kniga/show';
import {MINUTOCHKA} from './minutochka/show';
import {KOTLY} from './kotly/show';
import {GELODI} from './gelodi/show';
import {RIFMA} from './rifma/show';
import {ODETY} from './odety/show';
import {KLIM} from './klim/show';
import {KREDIT} from './kredit/show';
import {PALTO} from './palto/show';
import {KOSHEY} from './koshey/show';
import {GENIY} from './geniy/show';
import {GLAZA} from './glaza/show';
import {MASHA} from './masha/show';
import {GYDRI} from './gydri/show';
import {HARTMAN} from './hartman/show';
import {ADIDAS} from './adidas/show';
import {PINOCCHIO} from './pinocchio/show';

// The «Шахматный разбор» videos. Compositions get the key as a prop (props must stay plain JSON).
export const CHESS_SHOWS: Record<string, Show> = {slobody: SLOBODY, kniga: KNIGA, minutochka: MINUTOCHKA, kotly: KOTLY, gelodi: GELODI, rifma: RIFMA, odety: ODETY, klim: KLIM, kredit: KREDIT, palto: PALTO, koshey: KOSHEY, geniy: GENIY, glaza: GLAZA, masha: MASHA, gydri: GYDRI, hartman: HARTMAN, adidas: ADIDAS, pinocchio: PINOCCHIO};
