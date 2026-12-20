# Étude de cas – Benchmark de performances des Web Services REST

Le serveur [bank-rest](https://github.com/yassineamjad/tp8) expose également un catalogue identique de 1 440 articles dans 12 catégories avec Spring MVC, Jersey et Spring Data REST.

1. Démarrez le serveur, puis lancez `python3 prepare.py` pour les quatre plans JMeter et les identifiants de test.
2. Exécutez chaque plan pour `mvc`, `jersey` et `data`, en redémarrant le serveur entre les scénarios destructifs afin de retrouver les mêmes données.
3. Lancez `python3 summarize.py results/*.csv` pour latence, débit et erreurs. Pendant la charge, capturez le CPU et la mémoire du processus et le GC avec `jstat -gcutil PID 1000`.

```sh
mkdir -p results
jmeter -n -t read-heavy.jmx -Jvariant=mvc -Jport=8080 -Jthreads=50 -Jramp=60 -Jduration=600 -Jloops=-1 \
  -l results/mvc-read-heavy.csv
```

Les fichiers CSV de la vérification courte, lorsqu’ils sont présents, démontrent le fonctionnement des routes. Les durées et paliers longs de l’énoncé doivent être utilisés pour un rapport de capacité.
