
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;
using Npgsql;

namespace Pawhaven.Data
{
    public class ApplicationDbContextFactory
        : IDesignTimeDbContextFactory<ApplicationDbContext>
    {
        public ApplicationDbContext CreateDbContext(string[] args)
        {
            var connectionString =
                Environment.GetEnvironmentVariable(
                    "PAWHAVEN_POSTGRES_CONNECTION");

            if (string.IsNullOrWhiteSpace(connectionString))
            {
                throw new InvalidOperationException(
                    "PAWHAVEN_POSTGRES_CONNECTION is not configured.");
            }

            if (connectionString.StartsWith(
                "postgresql://",
                StringComparison.OrdinalIgnoreCase) ||
                connectionString.StartsWith(
                "postgres://",
                StringComparison.OrdinalIgnoreCase))
            {
                var uri = new Uri(connectionString);
                var userInfo = Uri.UnescapeDataString(uri.UserInfo);
                var separator = userInfo.IndexOf(':');

                if (separator < 0)
                {
                    throw new InvalidOperationException(
                        "Invalid PostgreSQL URL credentials.");
                }

                var builder = new NpgsqlConnectionStringBuilder
                {
                    Host = uri.Host,
                    Port = uri.IsDefaultPort ? 5432 : uri.Port,
                    Database = Uri.UnescapeDataString(
                        uri.AbsolutePath.TrimStart('/')),
                    Username = userInfo[..separator],
                    Password = userInfo[(separator + 1)..],
                    SslMode = SslMode.Require,
                    
                };

                connectionString = builder.ConnectionString;
            }

            var optionsBuilder =
                new DbContextOptionsBuilder<ApplicationDbContext>();

            optionsBuilder.UseNpgsql(connectionString);

            return new ApplicationDbContext(optionsBuilder.Options);
        }
    }
}
