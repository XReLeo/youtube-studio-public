# Videos for DIFA (Dipartimento di Fisica e Astronomia, Università di Bologna)

Rules for every video in this folder, on top of the studio `CLAUDE.md`. Where they conflict,
these win. Read on 2026-12-16; the University updates its policies, so re-check the sources
before publishing.

## 1. Video production and publication

### Logo, colours and fonts

From the [brand manual](https://www.unibo.it/it/allegati/ManualeMarchiodiAteneoesueapplicazioni.pdf/@@download/file/ManualeMarchiodiAteneoesueapplicazioni.pdf)
(January 2020), p. 72 unless noted:

- **The DIFA version of the University logo ("Marchio di Struttura") is required**, at the start
  and/or the end of the video: always on white, centred both ways, 50% of the frame width.
  Never change its shape, proportions or colours, and keep the clear area around it (p. 42).
- Use official files only; never redraw, recolour or assemble one. The DIFA version is not public: ask
  the author for it (Unibo intranet, or grafica.comunicazione@unibo.it). Until then drafts use the
  University logo from the [logo page](https://www.unibo.it/it/ateneo/statuto-norme-strategie-bilanci/immagine-identita-e-marchio).
- Full name on screen: Dipartimento di Fisica e Astronomia "Augusto Righi".
- **DIFA colour: green `#00843D`** (p. 50), required behind lower thirds; also allowed for
  backgrounds with text or graphics, for text and for infographics.
- **Fonts: at most two, chosen from Source Sans Pro, Merriweather, Calibri**, for all text in the
  video. This overrides the channel's CMU Serif.
- Lower thirds carry the full name: "Alma Mater Studiorum - Università di Bologna".
- Staff may use the logo freely for teaching, research, third mission and the related
  communication ([rules](https://www.unibo.it/it/ateneo/statuto-norme-strategie-bilanci/immagine-identita-e-marchio)).
  Questions: grafica.comunicazione@unibo.it (design), comunicazione@unibo.it (permission to use).

### Production and publication: RULES MISSING

Source: https://intranet.unibo.it/ateneo/Pagine/ProduzionePubblicazioneVideoStreaming.aspx

**The page needs an Unibo login and could not be read: none of its rules are in this file.**
Until the author pastes its text here:

- Never guess or fill in these rules from memory (formats, subtitles, channels, releases,
  authorisations, contacts).
- Do not call a video ready to publish. Remind the author that this part is missing.

## 2. Generative AI

This applies to our work: Claude writes the scenes and helps with scripts and translations.

### Which policy applies

- **Teaching and research policy** [D]: teaching, research and their dissemination, including
  communication about a teacher's or researcher's own teaching and research.
- **Administrative policy** [A]: institutional communication, i.e. what builds the University's
  public image (official sites and social channels, institutional presentations, event
  promotion). It also binds external collaborators.

Ask the author which case a video falls under, and record it in the video's `README.md`.
If unclear, follow both.

### Always [D, A]

- **A person decides and answers for the result.** GenAI supports judgement and never replaces
  it; it cannot be author or co-author. The author reviews every script, formula, number,
  image and translation before publication.
- **Check accuracy** against primary sources: facts, logic, data, plots, labels, and language
  that could be inappropriate or offensive. Keep the sources in the video's `references.md`.
- **Copyright and plagiarism**: output may depend on protected works. Cite other people's work,
  check that citations are real and correct, and use only material we have the rights to.
- **Never give a GenAI tool** (Claude included):
  - third parties' personal data without consent or another legal basis; in particular
    students' name, surname, e-mail or matricola;
  - confidential information or anything under an NDA;
  - unpublished work, ours or others', without adequate confidentiality guarantees.
  If such data turns up in a script or asset, stop and tell the author.
- **Synthetic data** must be declared as synthetic, and checked to be sensible in the real world.
- Check the tool's terms: who owns the output, and how privacy is handled.
- Consider the environmental cost: no needless generations.

### Generated images, video and audio

- Images and video for teaching **require declaring the GenAI use** [U1]. Check that they are
  relevant, correct, and respect privacy and copyright; rework them by hand if needed.
- "Non rappresentare persone, luoghi o fatti reali, salvo casi espressamente autorizzati." [U2]
- Do not reproduce works or styles traceable to specific people; check originality, and check
  details such as writing inside images [U2].
- Start from a detailed outline; a person always checks the result [U2].
- Synthetic voice: it must match the text, with suitable tone, pronunciation and pace, and no
  ambiguity on technical terms [U2].
- Translating teaching material does not require a declaration, but check it for bias,
  gender bias in particular [U1].

### Institutional communication only [A]

- Use GenAI tools authorised or provided by the University. Others are "fortemente
  sconsigliato", and whoever uses them bears full responsibility; consult the Responsabile per
  la Transizione Digitale (RTD) beforehand.
  **Claude's status has not been checked**: before starting such a video, ask the author to check
  https://intranet.unibo.it/ateneo/Pagine/StrumentiIntelligenzaArtificialeAteneo.aspx (login).
- No uses classed as high-risk by the AI Act.
- Before publishing, check content, style, language and tone against the institutional line:
  https://intranet.unibo.it/ateneo/Pagine/Comunicazione.aspx (login).

### Declaring the use of GenAI [C]

Substantial use in teaching, research and their dissemination must be declared [D]. State the
tool and version (or date of use), the period, what it was used for, and which parts.
A contract or publisher that asks for a specific form takes precedence.

The University gives models for theses, slides and handouts, not for videos. **Our adaptation**
of the slide model, to be confirmed by the author: a short note at the start, details in the
final credits and in the video description. On-screen text goes in `strings.yaml`; fill in only
real values.

Start:
> Alcuni contenuti e materiali grafici di questo video sono stati realizzati con il supporto di
> strumenti di intelligenza artificiale generativa (STRUMENTO, versione VERSIONE).

Credits and description:
> Dichiarazione dettagliata sull'uso della GenAI:
> - Modello e versione: ...
> - Periodo di utilizzo: ...
> - Modalità di utilizzo: ... (scene o minuti interessati)

For accountability, keep prompts and responses, be able to justify the use, and be able to tell
personal work from generated work. Record tool, version, period and use in the video's
`README.md` as the work goes on.

## Before publishing

- [ ] Logo, colour and font rules followed; missing part of section 1 filled in from the intranet page, and followed
- [ ] Applicable policy recorded; for institutional communication, tools and line checked
- [ ] Physics, numbers, citations and translation checked by the author
- [ ] Rights cleared for every image, clip, sound and font; no real people without authorisation
- [ ] GenAI declaration at the start, in the credits and in the description

## Sources

Base: https://www.unibo.it/it/ateneo/statuto-norme-strategie-bilanci/intelligenza-artificiale

- [D] [Policy, didattica e ricerca](https://www.unibo.it/it/allegati/policy-per-un-uso-etico-e-responsabile-dell2019intelligenza-artificiale-generativa-nelle-attivita-di-didattica-e-ricerca/@@download/file/Policy-Generative-AI.pdf)
- [A] [Policy, ambito amministrativo-gestionale](https://www.unibo.it/it/allegati/PolicyUsoAI_Amministrazione.pdf/@@download/file/PolicyUsoAI_Amministrazione.pdf)
- [C] [Citazione e trasparenza](https://www.unibo.it/it/ateneo/statuto-norme-strategie-bilanci/intelligenza-artificiale/citazione-GenAI)
- [U1] [Casi d'uso, didattica](https://www.unibo.it/it/ateneo/statuto-norme-strategie-bilanci/intelligenza-artificiale/Casi-uso-GenAI-personale-docente-didattica) (recommendations)
- [U2] [Casi d'uso, attività amministrative](https://www.unibo.it/it/ateneo/statuto-norme-strategie-bilanci/intelligenza-artificiale/Casi-uso-GenAI-attivita-amministrative) (recommendations, written for administrative work; we apply them to all DIFA videos)
