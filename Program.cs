
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Pawhaven.Data;
using Pawhaven.Models;
using Pawhaven.Services;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllersWithViews();

// Register services
builder.Services.AddScoped<GoogleCalendarService>();
builder.Services.AddScoped<BookingAvailabilityService>();

if (builder.Environment.IsDevelopment())
{
    builder.Services.AddDbContext<ApplicationDbContext>(options =>
        options.UseSqlite(
            builder.Configuration.GetConnectionString("DefaultConnection")));
}
else
{
    var postgresUrl =
        builder.Configuration.GetConnectionString("PostgresConnection");

    if (string.IsNullOrWhiteSpace(postgresUrl))
    {
        throw new InvalidOperationException(
            "PostgreSQL connection string is not configured.");
    }

    var uri = new Uri(postgresUrl);
    var userInfo = Uri.UnescapeDataString(uri.UserInfo);
    var separator = userInfo.IndexOf(':');

    if (separator < 0)
    {
        throw new InvalidOperationException(
            "Invalid PostgreSQL connection URL.");
    }

    var npgsqlBuilder = new NpgsqlConnectionStringBuilder
    {
        Host = uri.Host,
        Port = uri.IsDefaultPort ? 5432 : uri.Port,
        Database = Uri.UnescapeDataString(
            uri.AbsolutePath.TrimStart('/')),
        Username = userInfo[..separator],
        Password = userInfo[(separator + 1)..],
        SslMode = SslMode.Require
    };

    builder.Services.AddDbContext<ApplicationDbContext>(options =>
        options.UseNpgsql(npgsqlBuilder.ConnectionString));
}

builder.Services.AddIdentity<ApplicationUser, IdentityRole>(options =>
{
    options.Password.RequiredLength = 8;
    options.Password.RequireDigit = true;
    options.Password.RequireUppercase = true;
    options.Password.RequireLowercase = true;
    options.Password.RequireNonAlphanumeric = false;

    options.User.RequireUniqueEmail = true;
})
.AddEntityFrameworkStores<ApplicationDbContext>()
.AddDefaultTokenProviders();

builder.Services.ConfigureApplicationCookie(options =>
{
    options.LoginPath = "/Account/Login";
    options.AccessDeniedPath = "/Account/AccessDenied";
});

var app = builder.Build();

using (var scope = app.Services.CreateScope())
{
    await IdentitySeeder.SeedAsync(scope.ServiceProvider);
}

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Home/Error");
    app.UseHsts();
}

app.UseHttpsRedirection();
app.UseRouting();

app.UseAuthentication();
app.UseAuthorization();

app.MapStaticAssets();

app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}")
    .WithStaticAssets();

app.Run();
