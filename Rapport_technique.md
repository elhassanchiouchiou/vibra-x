# VIBRA-X — Rapport technique

**Auteur :** Elhassan (@elhassanchiouchiou)  
**Formation :** Master Smart Industry / Industrie 4.0  
**Date :** 13 décembre 2026  
**Statut :** prototype expérimental de surveillance vibratoire

[Site public](https://elhassanchiouchiou.github.io/vibra-x/) · [Dépôt du projet](https://github.com/elhassanchiouchiou/vibra-x)

## 1. Résumé et problématique

Les vibrations des machines tournantes constituent une source d'information sur leur comportement mécanique. VIBRA-X explore une chaîne embarquée d'acquisition, de traitement numérique et de supervision web. L'objectif est de mesurer l'accélération dynamique sur trois axes, de calculer des indicateurs vibratoires dans un FPGA et de visualiser les résultats sur un ordinateur. Le prototype vise la surveillance conditionnelle ; il ne prédit pas la durée de vie restante d'une machine.

## 2. Architecture fonctionnelle

```mermaid
flowchart LR
 A[ADXL362] -->|SPI| B[FPGA Artix-7]
 B --> C[Filtrage numérique]
 C --> D[RMS et Peak]
 D --> E[LED et 7-segments]
 C --> F[Trames UART]
 D --> F
 F -->|USB| G[Python]
 G --> H[Dashboard local]
 G --> I[CSV et FFT exploratoire]
```

Le site GitHub Pages constitue une branche de démonstration indépendante : il génère des signaux synthétiques et présente des observations expérimentales. Il ne reçoit pas les données du FPGA en direct.

## 3. Matériel et environnement

| Élément | Configuration |
|---|---|
| Carte | Digilent Nexys 4 DDR |
| FPGA | Xilinx Artix-7 xc7a100tcsg324-1 |
| Horloge | 100 MHz |
| Accéléromètre | ADXL362, plage ±2 g, résolution 12 bits |
| Acquisition | ODR nominale 400 Hz, SPI mode 0 à 1 MHz |
| Liaison PC | USB-UART, 115200 bit/s, 8N1 |
| Développement | Vivado 2018.1, Verilog, Python, HTML/CSS/JavaScript |

La sensibilité nominale à ±2 g est de 1 mg/LSB. Ici, mg signifie milli-g, et non milligramme : 1000 mg = 1 g d'accélération.

## 4. Conception RTL

| Fichier | Responsabilité |
|---|---|
| spi_master.v | Transactions SPI de 24 ou 64 bits |
| adxl362_driver.v | Réinitialisation, identifiant, configuration, lecture STATUS et lecture groupée XYZ |
| vibration_filter.v | Estimation de la composante continue et soustraction |
| rms_calculator.v | Accumulation d'énergie et racine carrée entière |
| display_7seg.v | Multiplexage, RMS à gauche et Peak à droite |
| uart_tx.v | Sérialisation 8N1 |
| data_streamer.v | Assemblage des trames et compteur de séquence |
| vibra_top.v | Intégration et logique d'alarme |
| contrainte.xdc | Affectation des broches et horloge |

Le pilote interroge le bit DATA_READY du registre STATUS avant une lecture groupée de six octets à partir de 0x0E. Les trois valeurs signées sont extraites sur 12 bits. Cette stratégie réduit le risque de mélanger des acquisitions par rapport à des lectures séparées ; elle ne constitue pas une validation indépendante du cadencement.

## 5. Traitement numérique

Pour chaque axe, l'estimation de la composante lente suit la relation `m[n] = m[n-1] + (a[n] - m[n-1])/32`. La sortie dynamique est `u[n] = a[n] - m[n-1]`. Le calcul est effectué en virgule fixe ; il retire la composante statique mais ne sépare pas parfaitement gravité et mouvement.

Pour N = 256 échantillons filtrés :

- RMS vectoriel = sqrt(sum(x² + y² + z²) / N).
- Peak vectoriel = sqrt(max(x² + y² + z²)).
- Facteur de crête = Peak / RMS, si RMS > 0.

Le FPGA utilise une racine carrée entière. La fenêtre dure nominalement 0,64 s à 400 Hz. Les indicateurs sont actualisés en fin de fenêtre, puis répétés dans les trames intermédiaires.

| État | RMS | Indication |
|---|---|---|
| NORMAL | < 50 mg | LED0 |
| WARNING | 50 à 149 mg | LED7 |
| DANGER | ≥ 150 mg | LED14 |

LED15 indique la reconnaissance du capteur. Les seuils sont expérimentaux et ne correspondent pas à une certification ou à une norme de sévérité vibratoire.

## 6. Protocole de transmission

Trame de 15 octets, ordre little-endian pour les champs de 16 bits.

| Octets | Champ |
|---|---|
| 0–1 | En-tête AA 55 |
| 2–3 | Identifiant d'échantillon non signé, modulo 65536 |
| 4–9 | X, Y, Z filtrés, trois entiers signés 16 bits |
| 10–11 | RMS non signé |
| 12–13 | Peak non signé |
| 14 | XOR des octets 2 à 13 |

À 400 trames/s, le débit utile sur la liaison 8N1 est de 60 000 bit/s, inférieur aux 115 200 bit/s configurés. Le récepteur recherche l'en-tête, vérifie le XOR et surveille les ruptures de séquence. Le XOR ne détecte pas toutes les corruptions possibles ; le compteur ne permet pas de détecter une perte en amont de sa création.

## 7. Supervision et analyse fréquentielle

Le backend PRO utilise pyserial, NumPy et un serveur HTTP Python local. Le navigateur interroge périodiquement `/data` ; `/csv` exporte les échantillons récents. Un CSV de session est enregistré localement. Le tableau de bord présente les signaux XYZ, le RMS, le Peak, les transitions d'état et les diagnostics de transmission.

La FFT exploratoire utilise 1024 échantillons, une suppression de moyenne et une fenêtre de Hann. Les amplitudes des trois axes sont combinées quadratiquement. Le pic est recherché entre 5 et 100 Hz ; la fréquence est masquée si l'amplitude maximale est inférieure à 5 mg. Le logiciel contrôle les identifiants consécutifs et exige un débit estimé entre 360 et 440 échantillons/s. À 400 Hz nominaux, la résolution des bins est 0,390625 Hz. Le débit est estimé à partir des temps de réception PC, et non mesuré directement sur le capteur. Une validation sur une excitation de fréquence connue reste nécessaire. La vitesse de rotation ne peut être déduite du pic sans confirmer qu'il correspond à la fréquence de rotation.

## 8. Résultats expérimentaux observés

Les captures d'écran du tableau de bord matériel montrent :

| Observation | RMS (mg) | Peak (mg) | Trames reçues affichées |
|---|---:|---:|---:|
| NORMAL | 9 | 36 | 6 099 |
| WARNING | 84 | 197 | 14 754 |

Une autre capture de diagnostics affiche 0 trame manquante et 0 checksum invalide. Ces résultats démontrent le fonctionnement de la chaîne de mesure et la variation de l'indicateur lors de sollicitations différentes. Ils ne constituent ni une mesure d'exactitude métrologique, ni une preuve d'identification d'un défaut de roulement. Les conditions d'essai détaillées, durées, fichiers CSV bruts et mesures de référence ne sont pas disponibles dans ce rapport. Le backend PRO a été inspecté dans sa version locale ; son fonctionnement FFT sur matériel n'est pas confirmé par ces captures.

## 9. Reproduction du prototype

1. Créer un projet RTL Verilog dans Vivado 2018.1 pour xc7a100tcsg324-1.
2. Ajouter les huit fichiers `.v` et `contrainte.xdc` du dossier FPGA ; sélectionner `vibra_top` comme module principal.
3. Générer le bitstream, connecter la carte et programmer le dispositif.
4. Vérifier LED15, puis attendre la première fenêtre RMS. Tester la variation des indicateurs avec une sollicitation légère et sûre de la table, sans frapper la carte.
5. Dans le dossier Backend, installer les dépendances : `python -m pip install -r requirements.txt`.
6. Identifier le port : `python -m serial.tools.list_ports -v`. Adapter la variable PORT au port réel (COM8 dans les essais).
7. Fermer les autres lecteurs série ; lancer `python vibra_web.py` ou `python vibra_web_pro.py` et ouvrir `http://127.0.0.1:8000`.
8. Arrêter par Ctrl+C. Conserver les CSV et consigner les conditions d'essai.

## 10. Limites et perspectives

- Validation de la fréquence réelle par mesure indépendante et excitation de référence.
- Vérification des seuils sur un banc de test, calibration et répétabilité.
- Tests RTL automatisés et vérification des contraintes temporelles.
- Amélioration de la robustesse du protocole (CRC, gestion des redémarrages et pertes).
- Capteur et montage adaptés à la bande de fréquences d'une machine réelle ; ne pas fixer une carte exposée sur un équipement en rotation.
- Archivage des mesures et publication de photos et vidéos réelles.

VIBRA-X reste un prototype pédagogique, non certifié pour la protection des machines et non validé pour la maintenance prédictive au sens de prédiction de panne.

## 11. Références techniques

- [Analog Devices — ADXL362](https://www.analog.com/en/products/adxl362.html)
- [Digilent — contraintes Nexys 4 DDR](https://github.com/Digilent/digilent-xdc/blob/master/Nexys-4-DDR-Master.xdc)
- [Dépôt VIBRA-X](https://github.com/elhassanchiouchiou/vibra-x)

Les détails RTL reposent sur les versions développées dans la conversation ; le contenu exact des fichiers téléversés dans GitHub n'a pas été audité indépendamment.
