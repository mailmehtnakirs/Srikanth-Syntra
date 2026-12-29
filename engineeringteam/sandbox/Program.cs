using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Hosting;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/add", (int a, int b) =>
{
    var sum = a + b;
    return Results.Ok(new { a, b, sum });
});

app.Run();
