
module.exports ={
    Saludar: (req, res) => {
        console.log('Received data:', req.body.msj);
        res.status(201).json({
            message: 'Se ha recibido '+req.body.msj+' en el metodo "xd"'
        });
    },
    LaBase: async (req, res) => {
        let query = "Select 2 + 2 as homla";
        const valor = await bd.Ejecutar(query);
        console.dir(valor);
        res.status(201).json({
            message: 'Se ha recibido '+valor[0].homla
        });
    },
    
};


