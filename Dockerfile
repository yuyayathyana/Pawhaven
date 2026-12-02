
# Stage 1: Build the application
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build

WORKDIR /src

# Copy project file and restore dependencies
COPY ["Pawhaven.csproj", "./"]
RUN dotnet restore "Pawhaven.csproj"

# Copy the remaining project files
COPY . .

# Publish the application
RUN dotnet publish "Pawhaven.csproj" \
    -c Release \
    -o /app/publish \
    /p:UseAppHost=false


# Stage 2: Run the application
FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS final

WORKDIR /app

COPY --from=build /app/publish .

# ASP.NET Core listens on Render's assigned port
ENV ASPNETCORE_HTTP_PORTS=8080

EXPOSE 8080

# Use Render's PORT environment variable when available
CMD ["sh", "-c", "dotnet Pawhaven.dll --urls http://0.0.0.0:${PORT:-8080}"]
