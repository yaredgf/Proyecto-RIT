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

function Binarizar(tesauro, texto)
{
	const lista = [];
    for (let i = 0; i < (Math.trunc(tesauro.length / 8)); i++) {
        lista.push(0);
    }

	for (let i = 0; i < tesauro.length; i++)
		if (tesauro[i].includes(texto))
		{
			lista[Math.trunc(i / 8)] += 2**(7-(i % 8))
            return lista
		}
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

	app.post('/Buscar', (req, res) => {
		
		console.log('Received data:', req.body.prompt);

		res.status(201).json({
			message: 'Se ha recibido '+req.body.msj+' en el metodo "omg"'
		});
	});

	app.listen(port, hostname, async () => {
		console.log('El server está ON');
		console.log('Las rocas hacen silencio porque el puerto "'+port+'" escucha');
		let data = await LeerIndice()
		console.log(data);
		console.log(data.subarray(0, 250).length);
	});
});