"""Main entry point for Blogt Modular Autonomous Content Publishing System."""

import click
import logging
import sys
from pathlib import Path
from typing import Optional, List

from .config import ConfigLoader, ConfigValidator
from .content.generator import ContentGenerator
from .publishing.publisher import MultiPlatformPublisher
from .storage.storage_manager import StorageManager
from .analytics.tracker import AnalyticsTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

@click.group()
@click.option('--config-dir', type=click.Path(), help='Configuration directory path')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.pass_context
def cli(ctx, config_dir, verbose):
    """Blogt - Modular Autonomous Content Publishing System"""
    ctx.ensure_object(dict)
    
    # Set up logging
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load configuration
    config_loader = ConfigLoader(config_dir)
    config = config_loader.load_config()
    
    # Validate configuration
    validator = ConfigValidator(config)
    if not validator.validate():
        errors = validator.get_errors()
        click.echo(f"Configuration validation failed:")
        for error in errors:
            click.echo(f"  - {error}")
        sys.exit(1)
    
    ctx.obj['config'] = config
    ctx.obj['config_loader'] = config_loader

@cli.command()
@click.option('--count', '-c', default=1, help='Number of articles to generate')
@click.option('--topic', '-t', help='Specific topic to generate content about')
@click.option('--strategy', '-s', help='Generation strategy to use (llm, template, hybrid)')
@click.option('--keywords', '-k', help='Comma-separated keywords for content generation')
@click.pass_context
def generate(ctx, count, topic, strategy, keywords):
    """Generate content using available strategies."""
    config = ctx.obj['config']
    
    # Get API key from environment
    import os
    llm_api_key = os.environ.get('OPENROUTER_API_KEY')
    
    # Initialize content generator
    generator = ContentGenerator(config, llm_api_key)
    
    # Prepare generation parameters
    topics = []
    if topic:
        topics = [topic] * count
    else:
        # Use default topics or generate random ones
        topics = [f"technology_topic_{i}" for i in range(count)]
    
    keyword_list = keywords.split(',') if keywords else []
    
    click.echo(f"Generating {count} articles...")
    
    generated_count = 0
    for i, gen_topic in enumerate(topics):
        try:
            content, used_strategy = generator.generate_content(
                topic=gen_topic,
                strategy=strategy,
                keywords=keyword_list
            )
            
            if content:
                click.echo(f"✓ Generated article {i+1}/{count}: '{content.metadata.title}' using {used_strategy}")
                generated_count += 1
            else:
                click.echo(f"✗ Failed to generate article {i+1}/{count}")
                
        except Exception as e:
            click.echo(f"✗ Error generating article {i+1}: {e}")
    
    click.echo(f"Successfully generated {generated_count}/{count} articles")

@cli.command()
@click.option('--article-id', help='Specific article ID to publish')
@click.option('--platform', '-p', multiple=True, help='Platforms to publish to (e.g., medium)')
@click.option('--publish-mode', default='simultaneous', type=click.Choice(['simultaneous', 'sequential']), 
              help='Publishing mode')
@click.pass_context
def publish(ctx, article_id, platform, publish_mode):
    """Publish content to configured platforms."""
    config = ctx.obj['config']
    
    # Initialize components
    storage_manager = StorageManager(config.get('data_dir', 'data'))
    publisher = MultiPlatformPublisher(config, storage_manager)
    
    if article_id:
        # Publish specific article
        article_data = storage_manager.load_article(article_id)
        if not article_data:
            click.echo(f"Article {article_id} not found")
            return
        
        # Reconstruct content object for publishing
        from .content.strategies import GeneratedContent
        content = GeneratedContent(
            content=article_data.get('content', ''),
            metadata=article_data.get('metadata', {})
        )
        
        platforms = list(platform) if platform else None
        results = publisher.publish_content(content, platforms=platforms, publish_mode=publish_mode)
        
        for result in results:
            if result.success:
                click.echo(f"✓ Published to {result.platform}: {result.url}")
            else:
                click.echo(f"✗ Failed to publish to {result.platform}: {result.error_message}")
    else:
        click.echo("Please specify an article ID to publish")

@cli.command()
@click.option('--count', '-c', default=3, help='Number of articles to generate and publish')
@click.option('--platform', '-p', multiple=True, help='Platforms to publish to')
@click.pass_context
def publish_batch(ctx, count, platform):
    """Generate and publish multiple articles in batch."""
    config = ctx.obj['config']
    
    import os
    llm_api_key = os.environ.get('OPENROUTER_API_KEY')
    
    # Initialize components
    storage_manager = StorageManager(config.get('data_dir', 'data'))
    generator = ContentGenerator(config, llm_api_key)
    publisher = MultiPlatformPublisher(config, storage_manager)
    
    platforms = list(platform) if platform else None
    
    click.echo(f"Generating and publishing {count} articles...")
    
    # Generate content
    topics = [f"batch_topic_{i}" for i in range(count)]
    generated_articles = generator.batch_generate(topics)
    
    published_count = 0
    for content, strategy in generated_articles:
        try:
            # Publish each article
            results = publisher.publish_content(content, platforms=platforms)
            
            for result in results:
                if result.success:
                    click.echo(f"✓ Published: {content.metadata.title} to {result.platform}")
                    published_count += 1
                else:
                    click.echo(f"✗ Failed to publish to {result.platform}: {result.error_message}")
            
            # Rate limiting
            time.sleep(2)
            
        except Exception as e:
            click.echo(f"✗ Error publishing article: {e}")
    
    click.echo(f"Successfully published {published_count} articles")

@cli.command()
@click.option('--days', '-d', default=30, help='Number of days to analyze')
@click.option('--output', '-o', help='Output file for analytics report')
@click.pass_context
def analytics(ctx, days, output):
    """View content analytics and performance metrics."""
    storage_manager = StorageManager(ctx.obj['config'].get('data_dir', 'data'))
    tracker = AnalyticsTracker(storage_manager)
    
    click.echo(f"Generating analytics report for the last {days} days...")
    
    # Get analytics data
    analytics_data = tracker.get_content_analytics(days=days)
    
    # Display summary
    click.echo(f"\n📊 Analytics Summary ({days} days)")
    click.echo(f"Total Articles: {analytics_data['total_articles']}")
    click.echo(f"Total Views: {analytics_data['total_views']:,}")
    click.echo(f"Total Reads: {analytics_data['total_reads']:,}")
    click.echo(f"Engagement Rate: {analytics_data['engagement_rate']:.2%}")
    
    click.echo(f"\nStrategy Distribution:")
    for strategy, count in analytics_data['strategy_distribution'].items():
        click.echo(f"  - {strategy}: {count} articles")
    
    click.echo(f"\nTop Topics:")
    sorted_topics = sorted(analytics_data['topic_distribution'].items(), 
                          key=lambda x: x[1], reverse=True)[:5]
    for topic, count in sorted_topics:
        click.echo(f"  - {topic}: {count} articles")
    
    # Save to file if requested
    if output:
        import json
        with open(output, 'w') as f:
            json.dump(analytics_data, f, indent=2)
        click.echo(f"\nAnalytics report saved to {output}")

@cli.command()
@click.option('--analyze', is_flag=True, help='Run optimization analysis')
@click.pass_context
def optimize(ctx, analyze):
    """Run content optimization analysis."""
    if analyze:
        click.echo("Running optimization analysis...")
        
        # This would analyze content performance and suggest improvements
        # For now, show a summary of optimization opportunities
        storage_manager = StorageManager(ctx.obj['config'].get('data_dir', 'data'))
        articles = storage_manager.list_articles()
        
        click.echo(f"\nOptimization Opportunities:")
        click.echo(f"Total articles in system: {len(articles)}")
        
        # Analyze for optimization opportunities
        unoptimized = sum(1 for a in articles if a.get('metadata', {}).get('earnings_multiplier', 1) <= 1.0)
        
        if unoptimized:
            click.echo(f"Articles needing optimization: {unoptimized}")
        
        click.echo("Use 'blogt optimize --analyze' to generate specific recommendations")
    else:
        click.echo("Use 'blogt optimize --analyze' to run optimization analysis")

@cli.command()
@click.option('--validate', is_flag=True, help='Validate configuration')
@click.option('--reload', is_flag=True, help='Reload configuration')
@click.pass_context
def config(ctx, validate, reload):
    """Manage system configuration."""
    if validate or reload:
        config_loader = ctx.obj['config_loader']
        
        if reload:
            config_loader.reload_config()
            click.echo("Configuration reloaded")
        
        if validate:
            validator = ConfigValidator(config_loader.load_config())
            if validator.validate():
                click.echo("✓ Configuration is valid")
            else:
                errors = validator.get_errors()
                click.echo(f"✗ Configuration validation failed:")
                for error in errors:
                    click.echo(f"  - {error}")
    else:
        click.echo("Use --validate or --reload flags")

@cli.command()
@click.pass_context
def status(ctx):
    """Check system status and platform availability."""
    storage_manager = StorageManager(ctx.obj['config'].get('data_dir', 'data'))
    publisher = MultiPlatformPublisher(ctx.obj['config'], storage_manager)
    
    click.echo("📡 System Status")
    click.echo("=" * 50)
    
    # Platform status
    platform_status = publisher.get_platform_status()
    click.echo(f"\nPlatform Status:")
    for platform, status in platform_status.items():
        status_icon = "✓" if status == "healthy" else "✗"
        click.echo(f"  {status_icon} {platform}: {status}")
    
    # Configuration status
    validator = ConfigValidator(ctx.obj['config'])
    config_valid = validator.validate()
    config_icon = "✓" if config_valid else "✗"
    
    click.echo(f"\nConfiguration Status: {config_icon}")
    if not config_valid:
        errors = validator.get_errors()
        for error in errors[:3]:  # Show first 3 errors
            click.echo(f"  - {error}")
    
    # Count available articles
    articles = storage_manager.list_articles()
    click.echo(f"\nAvailable Articles: {len(articles)}")
    
    click.echo(f"\nSystem ready for content generation and publishing!")

def main():
    """Entry point for the CLI."""
    try:
        cli()
    except KeyboardInterrupt:
        click.echo("\nOperation cancelled by user")
    except Exception as e:
        click.echo(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()