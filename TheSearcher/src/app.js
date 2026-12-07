const express = require('express');
const app = express();
const http = require('http');
const fs = require('fs');
const back = require('./backend.js');
//import {back} from './backend.js';
const { readFile } = require('node:fs/promises');


const hostname = '127.0.0.1';
const port = 3000;


async function LeerIndice()
{
	const data = await readFile('../IntegracionPropia/indice.bin'); // Devuelve un Buffer (subclase de Uint8Array)
    return data;
}
async function ObtenerTesauro()
{
	const data = await readFile('../IntegracionPropia/tesauro.txt'); // Devuelve tesauro
    return String(data).split("\n");
}
async function ObtenerIndiceURL()
{
	const data = await readFile('../IntegracionPropia/indiceUrl.txt'); // Devuelve tesauro
    retVal = [];
	docs = String(data).split("\n");
	for (let i = 0; i < docs.length; i++)
	{
		retVal.push(docs[i].split("||"))
	}
	return retVal;
}

function Binarizar(tesauro, texto)
{
	const lista = [];
    for (let i = 0; i < (Math.trunc(tesauro.length / 8)); i++) {
        lista.push(0);
    }

	for (let i = 0; i < tesauro.length; i++)
	{
		if (texto.includes(tesauro[i]))
		{
			lista[Math.trunc(i / 8)] += 2**(7-(i % 8))
		}
	}
	return lista
}

function contarBitsActivos(byte) {
	let contador = 0;
	// Aseguramos que se trate solo como un byte sin signo (0-255)
	let n = byte & 0xFF; 

	while (n > 0) {
		n &= (n - 1); // Apaga el bit encendido más a la derecha
		contador++;
	}
	return contador;
}


app.use(express.json()); 
app.use(express.urlencoded({ extended: true })); 


fs.readFile('./src/pagina/TheSearcher.html', (err, html) => {
	
	if(err)
	{
		throw err;
	}

	app.get('/', (req, res) => {
		res.statusCode = 200;
		res.setHeader('Content-type','text/html');
		res.write(html);
		res.end;
	});

	// Handle the POST request

	// todos los gets
	
	app.post('/xd', (req, res) => { back.Saludar(req, res)});

	app.post('/labd', (req, res) => { back.LaBase(req, res)});
	
	app.post('/omg', (req, res) => {
		
		console.log('Received data:', req.body.msj);
		
		res.status(201).json({
			message: 'Se ha recibido '+req.body.msj+' en el metodo "omg"'
		});
	});

	app.post('/Buscar', async (req, res) => {
		
		console.log('Received data:', req.body.prompt);
		let tesauro = await ObtenerTesauro();
		let indice = await LeerIndice();
		let indiceUrl = await ObtenerIndiceURL();
		binarizado = Binarizar(tesauro, req.body.prompt) 
		let lista = [];

		cantBytes = Math.trunc(tesauro.length / 8);
		for(let i = 0; i < indiceUrl.length; i++)
		{
			puntaje = 0;
			documento = indice.subarray(cantBytes * i, cantBytes * (i+1))
			// Comparacion
			for(let j = 0; j < cantBytes; j++)
			{
				coincidencia = (documento[j] & binarizado[j]);
				puntaje += contarBitsActivos(coincidencia);
			}
			indiceUrl[i].push(puntaje);
		}
		indiceUrl.sort((a, b) => Number(b[2]) - Number(a[2]));
		seleccion = indiceUrl.slice(0,20);
		respuesta = seleccion.map(function (n){return {titulo: n[1], urlArchivo:"", urlOriginal:n[1], fecha:n[0]}})

		// Respuesta
		console.log("procesadoooo")
		res.status(201).json({
			message: respuesta
		});
	});

	app.listen(port, hostname, async () => {
		console.log('El server está ON');
		console.log('Las rocas hacen silencio porque el puerto "'+port+'" escucha');
		
		//console.log(data.subarray(0, 250).length);
	});
});