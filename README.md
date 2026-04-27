## Descripción
En este proyecto se revisan dos piezas producidas en ECRIMESA, la *pieza_6855* (pequeña) y la *pieza_6375* (grande).      
Cada pieza tiene un numero de programa diferente:   
- prgAct = 1 cuando se produce la pieza grande.   
- prgAct = 2 cuando se produce la pieza pequeña.
## Conexion SSH
ssh siali@192.168.196.200 (Actualemente esta la torre pequeña con luz verde)
## IPs
IP PC: **192.168.0.24**   
IP PLC: **192.168.0.1**
## Cómo hacerlo funcionar en fabrica
Para levantar el programa principal:
```bash
docker-compose up
```
Para levantar system stats se abre otra terminal en la carpeta raiz y se ejecuta:
```bash
docker-compose -f docker-compose-system-stats.yml up
```
## Cómo simular el programa en casa
Para simular el programa deberas levantar el docker-compose correspondiente en funcion de la pieza que quieras simular:   
### Pieza pequeña:   
Dentro de [/cfgs/cfg_plc.json](cfgs/cfg_plc.json) se debera modificar la parte de señales simuladas de la siguiente forma:   
```python
"simulated": {
    "prgAct": [
        5.0,
        2
     ]
}
```
Despues, ejecutar:   
```bash
docker-compose -f docker-compose-simulated-pieza-pequeña.yml up
```

### Pieza grande:   
Dentro de [/cfgs/cfg_plc.json](cfgs/cfg_plc.json) se debera modificar la parte de señales simuladas de la siguiente forma: 
 ```python
"simulated": {
    "prgAct": [
        5.0,
        1
     ]
}
```
Despues, ejecutar:   
 ```bash
docker-compose -f docker-compose-simulated-pieza-grande.yml up
```




## Docker and requirements
We should use our image from `siali/main-base:157`, but if you need to add some python modules to the image (in case you need it in your project code), you should use the requirements.txt file for writing down python packages required. Then you should create the docker image using Dockerfile.



### Estructura del proyecto

```bash
├── cfgs
│   ├── cfg_models.json
│   └── cfg_plc.json
├── deploy
│   └── README.md
├── docker-compose-simulated-pieza-pequeña.yml
├── docker-compose-simulated-pieza-grande.yml
├── docker-compose.yml
├── Dockerfile
├── documentation
│   └── README.md
├── files
│   └── imgs
├── README.md
├── requirements.txt
├── src
│   ├── logger.py
│   ├── main.py
│   └── project_code.py
└── weights
    └── README.md
```
